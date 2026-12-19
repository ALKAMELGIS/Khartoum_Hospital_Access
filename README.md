# Hospital access in wartime Khartoum

**Planning hospital access for a city at war: robust, population-weighted location-allocation analysis of Khartoum Locality, Sudan**
Mohamed A. Alkamel and Eltaib S. Ganawa · University of Khartoum

When fighting closed or disrupted five of Khartoum Locality's eleven public hospitals in April 2023, the share of residents within five minutes' drive of a public hospital fell from **57.5%** to **35.2%**. No three-site plan restores the pre-war level; a robust four-site plan (C2 Jarash, C6 Dar Al-Fouad, C10 Best Care, C25) reaches **59.4%** with at most 1.7 points of regret across scenarios.

| Page | What it is |
|---|---|
| [`/`](index.html) | Landing page |
| [`/story/`](story/) | A guided story in fourteen steps (English and Arabic) |
| [`/web/`](web/) | Interactive map: scenarios, time standards, layers and a plan builder computed live from the drive-time matrix |
| [`/data/`](data/) | Drive-time matrix, model results, risk registers, GIS layers, editable workbook |
| [`/paper/`](paper/) | Abstract, key figures, citation |

Add `?lang=ar` to any page for Arabic.

## Method in brief
- Drive times from 332 census neighbourhoods (2008, 1,444,781 residents) to 39 sites (11 public hospitals, 28 candidates) from an OD cost matrix in ArcGIS Pro Network Analyst.
- Scenarios: S0 pre-war; S1 four hospitals closed; S1b five closed or disrupted.
- Exact p-median, MCLP, LSCP and p-centre (PuLP/CBC), a max–min robust MCLP, Gini efficiency–equity frontier, 300 Monte Carlo runs, single-facility knockout, facility and implementation risk matrices.

## Run locally
```
python -m http.server 8000   # then open http://localhost:8000
```
The site is static (d3 7.8.5 from cdnjs). `scripts/build_site_data.py` rebuilds `data/khartoum.json`.

## Limits
Population is from 2008 and does not reflect wartime displacement; drive times assume normal, uncongested roads.

## Licence and citation
Data: CC BY 4.0. Code: MIT (see `LICENSE`). Cite as in `CITATION.cff`. The manuscript is under peer review.
