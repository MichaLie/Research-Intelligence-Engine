'use strict';

// Shared by the companion and the portable worksheet.
function step(active,labels) {
  return `<div class="steps" role="group" aria-label="Progress">${labels.map((label,i)=>
    `<span ${i===active?'aria-current="step"':i<active?'class="done"':''}><b>0${i+1}</b> ${label}</span>`
  ).join('')}</div>`;
}

// Browsers with field-sizing handle typing, restored text and changes in width.
// Retain the same behaviour in older browsers, including newly opened details.
const autoSize = CSS.supports('field-sizing','content');
function fitField(field) {
  if(!field.clientWidth)return;
  field.style.height='auto';
  const border=field.offsetHeight-field.clientHeight;
  if(field.scrollHeight>field.clientHeight)field.style.height=field.scrollHeight+border+1+'px';
}
function fitFields(root) {
  if(!autoSize)root.querySelectorAll('textarea').forEach(fitField);
}
if(!autoSize){
  const area=document.getElementById('work');
  area.addEventListener('input',e=>{if(e.target.matches('textarea'))fitField(e.target);});
  area.addEventListener('toggle',e=>{if(e.target.open)fitFields(e.target);},true);
  window.addEventListener('resize',()=>fitFields(area));
}
