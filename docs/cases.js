// Fictional teaching material. See PRACTICE.md.
const cases = [
  {
    "title": "Flower strips in apple orchards",
    "question": "Do flower strips bring more wild bees into apple orchards, and do the orchards gain from it?",
    "report": "Flower strips work. In the Merrin valley, orchards with a strip received 6.0 wild bee visits per tree per hour, against 3.9 in orchards without one. A larger analysis of twelve orchards found the same pattern, so the effect now rests on two independent data sets, although the gap nearly vanished in the Tesk valley. The benefit reaches the crop: across 240 trees, fruit set rose from 28% to 31% (p = 0.02), which is strong evidence that strips raise fruit set. Bees also nest in the strips, so the strips are increasing the valley's bee population as well as drawing bees to the trees.",
    "sources": [
      {
        "id": "A",
        "title": "Field report, Merrin valley",
        "text": "Eight orchards took part in May 2021. Four, chosen by lot, had a flower strip. We watched 30 trees in each orchard. Mean wild bee visits per tree per hour, by orchard: with a strip 6.1, 5.4, 6.8, 5.7; without a strip 3.9, 4.4, 3.2, 4.1."
      },
      {
        "id": "B",
        "title": "Combined analysis of twelve orchards",
        "text": "We combined two sets of visit counts. Set 1 was reused from an earlier field report: eight orchards, 30 trees in each, May 2021, 6.0 visits per tree per hour with a strip and 3.9 without. Set 2 was new: four orchards in the Tesk valley, with a strip 5.0 and 4.1, without a strip 4.6 and 4.3. Giving each of the twelve orchards equal weight, the means were 5.5 and 4.1."
      },
      {
        "id": "C",
        "title": "Fruit set in the Merrin orchards",
        "text": "We measured fruit set (the share of blossoms that became fruit) on the same 240 trees. Means by orchard: with a strip 36, 27, 34 and 27%; without a strip 33, 25, 30 and 24%. Comparing 120 trees with 120 trees, the means were 31% and 28% (t-test, p = 0.02)."
      },
      {
        "id": "D",
        "title": "Nest search, Merrin valley",
        "text": "In June 2021 we searched the four flower strips for ground nests of wild bees and found nests in three. This was the first nest search in the valley, and it covered the strips only."
      }
    ],
    "claims": [
      {
        "text": "In the Merrin valley in May 2021, orchards with a flower strip received more wild bee visits than orchards without one.",
        "answer": "supported",
        "why": "Excerpt A gives one mean per orchard, and the orchard is what received a strip. The lowest strip orchard (5.4) is above the highest orchard without a strip (4.4), and the strips were allocated by lot. The claim stays with the valley and year that were studied. Rejecting it because other parts of the report are weak would also be a mistake.",
        "atlas": [
          "F6"
        ]
      },
      {
        "text": "The combined analysis of twelve orchards independently replicates the Merrin result.",
        "answer": "overstated",
        "why": "Set 1 in excerpt B is the Merrin study again: same month, same eight orchards with 30 trees each, same means, and B says it was reused. The only new evidence is Tesk, where the means were 4.55 with a strip and 4.45 without. The twelve-orchard average gets its gap almost entirely from Merrin.",
        "atlas": [
          "D1",
          "D3"
        ]
      },
      {
        "text": "The comparison of 240 trees is strong evidence that flower strips raise fruit set.",
        "answer": "overstated",
        "why": "Strips were given to orchards, so there are eight independent units, four on each side. Trees in one orchard share soil, weather and care. By orchard, the two groups overlap widely (27 to 36% and 24 to 33%). The test treats 240 tree observations as independent evidence about the strips. A real effect remains possible; this comparison does not show it strongly.",
        "atlas": [
          "B5",
          "D1"
        ]
      },
      {
        "text": "In the four Tesk orchards, mean visit rates were almost the same with and without a strip.",
        "answer": "supported",
        "why": "Excerpt B gives 5.0 and 4.1 with a strip, 4.6 and 4.3 without: means of 4.55 and 4.45. The claim describes these four orchards. It does not say that strips have no effect in Tesk, which two orchards on each side could not show.",
        "atlas": [
          "F6"
        ]
      },
      {
        "text": "The flower strips increased the number of wild bees living in the Merrin valley.",
        "answer": "uncertain",
        "why": "The deciding observation is missing. Excerpt D found nests in the strips, but nobody searched before the strips were sown or anywhere else. The bees could be additional, or they could have moved in from nearby. More visits in excerpt A fit both explanations.",
        "atlas": [
          "D3"
        ]
      }
    ],
    "defend": "A grower wants to sow flower strips to get more apples. What would you tell them, and which excerpt would you point to?",
    "debrief": "An excellent answer separates bee visits from fruit. It keeps the Merrin result on visits and says why that result holds when the fruit result does not, although both come from the same eight orchards: the visits separate cleanly orchard by orchard, and the fruit figures overlap. It recognises Merrin inside the combined analysis and asks what Tesk shows alone. It counts orchards when judging the strips. It leaves the population question open and can name the missing observation, such as nest counts before sowing or in places without strips. It distinguishes fruit set from harvested yield. It leaves open whether strips help the crop."
  },
  {
    "title": "Nesting rafts for terns",
    "question": "Do floating rafts help terns breed on lakes?",
    "report": "The rafts are a success. In 2022, lakes with a raft held 18 breeding pairs on average, against 11 on lakes without one. That gap of seven pairs per lake shows what the rafts achieved in their first season. A drone survey, made without knowledge of the ground totals, came within one nest of the ground count in each group of lakes. The raft effect has therefore been confirmed by a second, independent test. The birds also breed well on the rafts: three quarters of raft nests raised at least one chick, a better result than nests on the shore achieve.",
    "sources": [
      {
        "id": "A",
        "title": "Ground count, 13 June 2022",
        "text": "Observers counted breeding pairs of terns at ten lakes, taking one occupied nest as one pair and including nests on rafts and on the shore. Lakes 1 to 5, each with a raft: 15, 24, 17, 21, 13. Lakes 6 to 10, without rafts: 9, 12, 12, 9, 13."
      },
      {
        "id": "B",
        "title": "Drone survey, 14 June 2022",
        "text": "We photographed lakes 1 to 10 from the air and counted occupied nests in the images. The person counting had not seen any ground totals. We found 89 nests at lakes 1 to 5 and 56 at lakes 6 to 10."
      },
      {
        "id": "C",
        "title": "Raft project log",
        "text": "March 2022: one raft anchored on each of lakes 1 to 5. For the file, breeding pairs in June 2021: lakes 1 to 5 had 14, 22, 17, 19 and 13; lakes 6 to 10 had 8, 12, 10, 9 and 11."
      },
      {
        "id": "D",
        "title": "Chick record, summer 2022",
        "text": "Of the 90 pairs at lakes 1 to 5, 40 nested on the rafts and 50 on the shore. We followed the 40 raft nests until the chicks could fly, and 30 of them raised at least one chick. The wardens had no time to follow the shore nests."
      }
    ],
    "claims": [
      {
        "text": "The 2022 gap of seven pairs per lake shows what the rafts achieved.",
        "answer": "overstated",
        "why": "The gap was there before the rafts. From the log in excerpt C, the 2021 means were 17 and 10 pairs, a gap of seven. In 2022 they were 18 and 11, again seven. Both groups grew by one pair per lake on average. The lakes that received rafts already had more terns, so the 2022 gap alone cannot be credited to the rafts. The change in the absence of the rafts remains unknown.",
        "atlas": [
          "B4",
          "D1"
        ]
      },
      {
        "text": "The ground and drone counts agree closely on the total nests in each group of lakes.",
        "answer": "supported",
        "why": "The ground count adds up to 90 and 55; the drone found 89 and 56. The two counts were a day apart, and the person reading the images had not seen the ground totals. The totals agree closely. Both methods could still miss the same nests.",
        "atlas": [
          "F6"
        ]
      },
      {
        "text": "Nests on the rafts were more successful than nests on the shore.",
        "answer": "uncertain",
        "why": "Excerpt D gives 30 of 40 raft nests, and the 50 shore nests were not followed. The comparison has only one side. The report supplies the other side without a source; it may be general knowledge or a guess. Raft nests could have done better, worse or the same.",
        "atlas": [
          "C8",
          "D3"
        ]
      },
      {
        "text": "In 2022, lakes with a raft held more breeding pairs on average than lakes without one.",
        "answer": "supported",
        "why": "Excerpt A gives 90 pairs on five lakes and 55 on the other five, so 18 and 11 on average. The claim describes the difference in 2022 and gives no cause. That makes it a different claim from the one that credits the rafts.",
        "atlas": [
          "F6"
        ]
      },
      {
        "text": "The drone survey is a second, independent test of whether rafts increase tern numbers.",
        "answer": "overstated",
        "why": "The drone counted nests on the same ten lakes one day later. It tests the counting. A second test of the rafts would need other lakes or another comparison. If the ground count misleads about the rafts because the lakes differed beforehand, the drone count misleads in the same way.",
        "atlas": [
          "D1"
        ]
      }
    ],
    "defend": "The project has money for five more rafts. How would you place them, and what would you count, so that next year's numbers can answer the question?",
    "debrief": "An excellent answer finds the earlier counts in the project log and compares the change in each group, where the report compared one year only. It sees that close agreement between two counts can be real and still say nothing new about the rafts. It keeps the two descriptive claims while rejecting the causal one built on them. It notices that the shore figure has no source. For the next rafts, it assigns a raft to one lake in each matched pair by lot, leaves the other without a raft, counts all lakes before and after, and follows nests on the shore as well as on the rafts."
  }
];
