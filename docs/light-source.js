/* Optional public DOI lookup, called only after an explicit click. No model or credentials. */
'use strict';
const LightPaper = (() => {
  const clean=Light.clean, limit=8*1024*1024;
  const ebi='https://www.ebi.ac.uk/europepmc/webservices/rest/';
  const ncbi='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/';
  function doiOf(input) {
    const doi=input.trim().replace(/^(?:doi:\s*|https?:\/\/(?:dx\.)?doi\.org\/)/i,'').toLowerCase();
    if(doi.length>220 || !/^10\.\d{4,9}\/[-._;()/:a-z0-9]+$/i.test(doi))
      throw Error('Enter one public DOI or a doi.org link. For other sources use the passage boxes.');
    return doi;
  }
  async function read(url,signal) {
    const c=new AbortController(),cancel=()=>c.abort();
    if(signal.aborted)throw Error('Cancelled.');
    signal.addEventListener('abort',cancel,{once:true});
    const timer=setTimeout(cancel,16000);
    try {
      const res=await fetch(url,{signal:c.signal,credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer'});
      if(!res.ok)throw Error('Service unavailable.');
      if(Number(res.headers.get('Content-Length'))>limit)throw Error('Article too large.');
      const reader=res.body.getReader(),decoder=new TextDecoder();
      let size=0,text='';
      while(true) {
        const {done,value}=await reader.read();
        if(done)break;
        size+=value.byteLength;
        if(size>limit){cancel();throw Error('Article too large.');}
        text+=decoder.decode(value,{stream:true});
      }
      return text+decoder.decode();
    } finally {clearTimeout(timer);signal.removeEventListener('abort',cancel);}
  }
  function metadata(data,doi) {
    const records=data?.resultList?.result;
    if(!Array.isArray(records)||records.length!==1||Number(data.hitCount)!==1||
       records[0].doi?.toLowerCase()!==doi)throw Error('No unique DOI match. Check the citation in the original article.');
    const r=records[0];
    const flags=[r.isRetracted,...(r.pubTypeList?.pubType||[]),JSON.stringify(r.commentCorrectionList||{})].join(' ');
    const notice=/^\s*\[?(?:(?:author|publisher|editorial) )?(?:retracted\b|retraction\b|withdrawn\b|erratum\b|corrigendum\b|expression of concern\b|correction\s*(?:to\b|:))/i.test(r.title||'');
    if(notice||/retract|withdrawn|erratum|corrigend|expression of concern|correct(?:ion|ed)/i.test(flags)||['Y','TRUE','1'].includes(String(r.isRetracted).toUpperCase()))
      throw Error('Possible publication notice. Check the publisher and any corrections before using this source.');
    if(r.isOpenAccess!=='Y'||!/^PMC[1-9]\d{0,10}$/.test(r.pmcid)||!/^cc (?:by|by-sa|by-nc|by-nc-sa|0)$/i.test(r.license||''))
      throw Error('No supported open copy was identified. Use a short passage you are allowed to share.');
    return {doi,pmcid:r.pmcid,title:String(r.title||''),authors:String(r.authorString||''),year:String(r.pubYear||'')};
  }
  function extract(xml,record) {
    // Drop the journal DTD. Never evaluate external content or insert article markup into HTML.
    if(/<!ENTITY|<!DOCTYPE[^>]*\[|<\?xml-stylesheet/i.test(xml))throw Error('Unsupported article format.');
    const doc=new DOMParser().parseFromString(xml.replace(/<!DOCTYPE[^>]*>/i,''),'application/xml');
    const articles=doc.getElementsByTagName('article');
    const root=doc.documentElement;
    if(doc.querySelector('parsererror')||articles.length!==1||
      !(root===articles[0]||(root.localName==='pmc-articleset'&&articles[0].parentNode===root)))
      throw Error('Expected one readable article.');
    const a=articles[0],meta=a.querySelector(':scope > front > article-meta'),body=a.querySelector(':scope > body');
    if(!meta||!body)throw Error('Missing publication data or body.');
    const value=(n)=>clean(n?.textContent||'');
    const ids=k=>[...meta.querySelectorAll(':scope > article-id[pub-id-type="'+k+'"]')].map(value);
    const pmcs=ids('pmcid'),dois=ids('doi');
    if(pmcs.length!==1||pmcs[0]!==record.pmcid||dois.length!==1||dois[0].toLowerCase()!==record.doi)
      throw Error('The publication identifiers do not agree. Check the source before proceeding.');
    const licence=[...meta.getElementsByTagNameNS('*','license_ref')].map(value).find(x=>
      /^https?:\/\/creativecommons\.org\/(?:licenses\/by(?:-nc)?(?:-sa)?|publicdomain\/zero)\/\d+\.\d+\/?$/i.test(x));
    if(!licence)throw Error('Could not confirm an open licence in the article.');
    if(/retract|correct|expression-of-concern/i.test(a.getAttribute('article-type')||'')||
       [...meta.getElementsByTagName('related-article')].some(x=>/retract|correct|erratum|concern/i.test(x.getAttribute('related-article-type')||'')))
      throw Error('Possible publication notice. Check the publisher before proceeding.');
    const paras=[];
    function append(node,head) {
      // Preserve source text boundaries. Omit equations and table cells from the picker.
      for(const p of node.querySelectorAll('p')){
        if(p.closest('fig,table,table-wrap,boxed-text,fn,ref-list,supplementary-material')||p.parentElement.closest('p'))continue;
        const sections=[];
        for(let e=p.parentElement;e&&e!==node;e=e.parentElement)
          if(e.localName==='sec')sections.unshift(value(e.querySelector(':scope > title')));
        const loc=[head,...sections].filter(Boolean).join(' / ')||'Body';
        const copy=p.cloneNode(true);
        for(const e of copy.querySelectorAll('inline-formula,disp-formula,alternatives,tex-math,graphic,media'))e.replaceWith(' ⟦omitted⟧ ');
        for(const e of copy.querySelectorAll('xref'))if(e.previousSibling?.textContent?.match(/[\p{L}\d]$/u))e.before(' ');
        const text=value(copy);
        if(!text)continue;
        const ix=paras.length+1;
        paras.push({at:loc+' · ¶'+ix,text});
      }
    }
    const abs=meta.querySelector(':scope > abstract');
    if(abs)append(abs,'Abstract');
    const n=paras.length;
    append(body,'');
    if(paras.length===n)throw Error('The article body was not readable.');
    return {...record,licence,paras};
  }
  async function find(input,signal,onProgress=()=>{}) {
    const doi=doiOf(input);
    onProgress('Looking up the DOI in Europe PMC…');
    let body;
    try{body=JSON.parse(await read(ebi+'search?query='+encodeURIComponent('DOI:"'+doi+'"')+'&format=json&resultType=core&pageSize=3',signal));}
    catch {throw Error('Europe PMC could not be reached. Retry or paste your own passage.');}
    const record=metadata(body,doi);
    const pmc=record.pmcid;
    const routes=[['PubMed Central',ncbi+'efetch.fcgi?db=pmc&id='+pmc.slice(3)+'&retmode=xml'],['Europe PMC',ebi+pmc+'/fullTextXML']];
    for(const [provider,url] of routes){
      if(signal.aborted)throw Error('Cancelled.');
      onProgress('Reading the open copy from '+provider+'…');
      let xml;
      try{xml=await read(url,signal);}catch{continue;}
      // Identifier, licence and publication warnings must never be treated as transport failures.
      return {...extract(xml,record),provider,fetched:new Date().toISOString()};
    }
    throw Error('The open text did not load. Retry or paste the passages yourself.');
  }
  function sentences(text) {
    const parts=typeof Intl.Segmenter==='function'
      ? Array.from(new Intl.Segmenter('en',{granularity:'sentence'}).segment(text),o=>o.segment)
      : text.split(/(?<=[.!?])\s+(?=[A-Z])/u);
    return parts.map(clean).filter(Boolean);
  }
  function exists(e,paper){
    return !!paper&&!!e.text.trim()&&!e.text.includes('⟦omitted⟧')&&paper.paras.some(p=>p.at===e.at&&p.text.includes(clean(e.text)));
  }
  return {find,doiOf,metadata,extract,sentences,exists};
})();
