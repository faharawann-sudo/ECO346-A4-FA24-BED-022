# ECO346 Assignment 4 (Section B): Foreign remittances across Pakistan's districts

**Roll number:** FA24-BED-022 | **Language:** Python (pandas, geopandas, mapclassify, matplotlib) | **Code:** `code/analysis.py` (reads every file straight from the course repo URL; run `python code/analysis.py`)

**Focus district:** N = 22, so k = ((22 - 1) mod 126) + 1 = 22. The 22nd row of `pslm2019_district_codes.csv` is **North Waziristan (dist_code 122)**.

**Definitions.** A household receives foreign remittances if `hh_inc_remit_for > 0`. The 19 households with a missing value (out of 19,556) are left out of every share. Share = sum of `hhweight` of receiving households / sum of `hhweight` of all households with a value, in %. All maps use UTM zone 42N (EPSG:32642).

## Question 1: District shares and the join

**1.1** Weighted shares and household counts are computed for all 126 PSLM districts (`figures/district_shares.csv`). Typical picture: median district share 1.9 %, highest Hangu (37.7 %).

**1.2** The join to the map is on `dist_code`.
- Map units that receive a value: **126** (of 133 map units; the 7 others are Gilgit-Baltistan, Azad Jammu and Kashmir and 5 Balochistan districts: Panjgur, Jhal Magsi, Chagai, Zhob, Musakhel)
- Districts with fewer than 50 households: **7** (Sherani 26, Duki 37, Shaheed Sikandar Abad 37, Lasbela 43, Kohlu 44, Awaran 46, Gwadar 49)
- Districts with a share of exactly zero: **43**

## Question 2: When quantiles break down

**2.1** Five-class quantile breaks (upper edges of the classes): **0, 0.771, 3.619, 9.570, 37.683**.
What goes wrong: the first break is 0. 43 districts (34 % of 126) have a share of exactly zero, which is more than the 20 % (about 25 districts) that the first class should hold. The first class swallows all 43 zeros, so it is a "class" that contains a single value, and the second class gets only 8 districts instead of 25 (class sizes 43 / 8 / 25 / 25 / 25). Quantile breaks assume few tied values; with a large pile of ties at zero they cannot split the data into equal groups.

**2.2** `figures/q2_own_vs_fisher_jenks.svg` (same blue palette, gray = not surveyed, red hatching = fewer than 50 households).

![Q2 own classes vs Fisher-Jenks](figures/q2_own_vs_fisher_jenks.svg)

| Map | Class upper limits (% of households) | Districts per class |
|---|---|---|
| A. Own design (zero as its own class, then quartiles of the 83 positive shares) | 0 / 2.0 / 5.3 / 11.8 / 38.0 | 43 / 21 / 21 / 20 / 21 |
| B. Fisher-Jenks, 5 classes (`mapclassify.FisherJenks`) | 2.746 / 8.390 / 15.844 / 25.892 / 37.683 | 71 / 28 / 16 / 6 / 5 |

(Class 2 of map A runs from just above 0 to 2.0; 38.0 is the maximum 37.683 rounded up.)

**2.3** *(73 words)* My classes answer the question readers actually ask: where does nobody in the sample receive remittances, and who is high or low among the rest? Zero gets its own colour, and the other four classes hold about 21 districts each, so every colour is used. Fisher-Jenks puts 71 of 126 districts (56 %) in one pale class, mixing true zeros with districts near 2.7 %, and leaves five districts alone in the top class.

## Question 3: Province against district

**3.1** Weighted provincial shares (from the household file, Islamabad with Punjab):

| Province | Share of households receiving foreign remittances |
|---|---:|
| Khyber Pakhtunkhwa | **12.7 %** |
| Punjab (with Islamabad) | **5.6 %** |
| Sindh | **0.3 %** |
| Balochistan | **0.4 %** |

**3.2** `figures/q3_province_vs_district.svg`: province map beside district map, one common colour scale (0 to 38 %).

![Q3 province vs district](figures/q3_province_vs_district.svg)

**3.3** *(73 words)* The province map paints every district in a province the same shade, so it hides the spread inside it. Khyber Pakhtunkhwa averages 12.7 %, yet Hangu (37.7 %) and Kurram (36.1 %) are around three times that, while D. I. Khan and Lakki Marwat are near 2 %. Punjab's 5.6 % hides Gujrat at 29.1 %. Sindh and Balochistan look uniformly empty, hiding that the only visible exceptions there (Kashmore, Nushki) are small.

## Question 4: Your focus district (North Waziristan)

**4.1** Share = **23.8 %**; households in the file = **74**; Fisher-Jenks class = **4** (range 15.8 to 25.9 %, with 1 = lowest).

**4.2** *(74 words)* A zero share does not prove nobody in the district receives money from abroad; it only says none of the sampled households did, and a small sample easily misses a rare event. North Waziristan is not zero: 15 of its 74 sampled households receive remittances. But 74 households is small, and the 95 % interval is wide (about 13 to 40 %), so class 4 could easily be class 3 or 5.

## Question 5: Critique and redesign

**Three weaknesses of my Fisher-Jenks map (Chapter 7 checklist):**
1. **Classification.** Fisher-Jenks places 71 of 126 districts in the lowest class (0 to 2.7 %), so the 43 zeros and the districts near 2 % look identical, while 11 districts share the top two classes. The classes are driven by a few extreme values, and one class hides the real zero/non-zero difference.
2. **Sample sizes.** Shares are drawn with the same certainty whether a district has 26 or 700 households. The hatching for 7 small districts is easy to miss, and 116 of 126 districts' 95 % intervals reach into at least two classes, so many colour differences are noise.
3. **Area against people.** Large, sparsely populated Balochistan districts and the large gray unsurveyed areas dominate the map, while small, populous districts (Karachi, Lahore, Peshawar) are hardly visible.

**Redesign** (fixes weakness 1 and 2, the most serious): `figures/q5_redesign_intervals.svg`, a dot plot of all 126 districts with 95 % intervals, grouped by province, sorted by share, with n shown and the provincial share as a dashed line.

![Q5 redesign](figures/q5_redesign_intervals.svg)

**What the redesign shows and gives up** *(130 words)*: It shows how precise each estimate is. The median 95 % interval is 7.1 percentage points wide (9.8 for districts under 50 households, 4.0 for those with 200 or more), so most neighbouring districts in the map are statistically indistinguishable. It shows that the real differences are large ones: Gujrat stands out in Punjab, Hangu, Kurram, Swat and Lower Dir in Khyber Pakhtunkhwa, and almost all of Sindh and Balochistan sit at or near zero. Zero districts appear as dots on zero with an interval, not as "nothing". It gives up geography: you cannot see that high-remittance districts cluster in northern Khyber Pakhtunkhwa and north-eastern Punjab. The intervals use effective sample size and ignore clustering by PSU, so they are somewhat too narrow; the unsurveyed districts are missing, not gray.
