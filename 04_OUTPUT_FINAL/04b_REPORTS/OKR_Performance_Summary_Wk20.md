# OKR Performance Summary — Week 20

**Period:** 2026 1H | **Updated:** May 15, 2026 | **Author:** Chris McMullen (via Claude Code)

---

## BLUF

4 of 9 objectives are Behind or At Risk. Brand and HCP are on track; Acquisition CAC, Retention, Retail revenue, and the JV facility are the critical gaps heading into June.

| Status | Count | Objectives |
|--------|-------|------------|
| **On Track** | 3 | Brand, Supply Chain (CJ), HCP |
| **Behind** | 5 | Acquisition, Science/Reg (BP), Retention, Retail, Supply Chain (JV) |
| **At Risk** | 1 | Science |

---

## Healthy Aging Platform (4 objectives)

### Brand — On Track
**Lead:** Mike | **Latest Update:** Week of 05-12

**Last 2 Weeks:**
- Brand Strategy v1 cascaded to working teams 5/13
- Updated shipper artwork
- Liver in-box collateral ready to print
- Creative Director offer accepted — starts 6/3
- Target roller cart v1 artwork
- Blood Pressure channel kickoffs

**Next 2 Weeks:**
- Website briefing 5/20
- Landing Page updates (Jurni)
- Brand x Regulatory weekly working sessions
- Insights director starting 5/20
- Evergreen brand shoot planning & pre-production

### Acquisition — Behind
**Lead:** Ari / Madeline / Daley | **Target:** Spend >$10M/mo at <$225 DTC CAC; 2.5x LTV:CAC; Cholesterol 3k→6k/mo; CAC $300→$200

**Last 2 Weeks:**
- CAC dropped significantly MoM while maintaining volume
- Increased Meta spend (32%) — wins with ASC and CASC campaign types
- TV came in at 25% of spend, lowering almost 50% MoM
- Podcast at 15% of mix — Tucker and Dan Bongino top shows

**Next 2 Weeks:**
- Smaller channels shut off until video wins emerge
- Lowering TV split from 60/40 to 70/30 liver/cholesterol to approach $200 DTC CAC
- Early cholesterol LTV data similar to liver, but higher CAC hurts LTV:CAC ratio
- New cholesterol dossier delivered — pushing slightly riskier claims

### Science / Reg (Blood Pressure) — Behind
**Lead:** Guru / Isadora / Christina | **Target:** BP launch by 8/10

**Last 2 Weeks:**
- Regrouped on timeline for launch 8/10
- Website redesign timeline may affect launch — still pending
- Finalized insert cards and sleeves

**Next 2 Weeks:**
- Channel strategy kickoff calls
- Launch channel plans finalized with leadership — briefs starting
- Message testing wraps up
- Regulatory Affairs Manager (Jackie) start date confirmed

### Science — At Risk
**Lead:** Guru / Vasu | **Target:** 3 clinical trials, 4+ partnerships, 8+ SAB members, 20+ KOLs

**Last 2 Weeks:**
- No update provided this cycle

**Next 2 Weeks:**
- Finalize SAB members
- Align on PRO Study PRD and partner

---

## Customer Journey (2 objectives)

### Retention — Behind
**Lead:** Thomas / Libby | **Target:** M3 DTC subscription retention 38%→44% by 6/30

**Last 2 Weeks:**
- Finalized pamphlet and Pause campaign
- Winback 2/3 and annual campaign development ongoing
- Launched RFM v2
- Acquisition + Retention project ongoing

**Next 2 Weeks:**
- Review last 2 months retention results & levers
- Analyze Tapp vs Typeforms results
- Launch pause, annual, and winback 2/3 campaigns
- Launch v3 RFM
- Complete customer portal design

### Supply Chain (Customer Journey) — On Track
**Lead:** Abid / Salim | **Target:** 3-5 new packing lines; loyalty gifting solution live

**Last 2 Weeks:**
- Supported retention loyalty gifting test

**Next 2 Weeks:**
- Supporting retention on pamphlet initiative

---

## Channel Expansion (2 objectives)

### HCP — On Track
**Lead:** Alix | **Target:** 2,893 IQVIA clinics (4+ touches), 2.5k GIs/Hepatologists (20% acceptance), 9 trade shows (2k+ leads)

**Last 2 Weeks:**
- DDW: Abstract presented and published, 141 leads collected
- Hosted first Dose Social
- 3 KOLs ready to sign — waiting on legal
- 81 new clinic contacts added

**Next 2 Weeks:**
- 1,500 additional IQVIA Clinic outreach calls
- Maintain sample acceptance rate above 20%
- Complete 150 total inservices
- GHAAP Regional tradeshow in TX

### Retail — Behind
**Lead:** Johnny | **Target:** 2X retail revenue to ~$12M for 1H'26

**Last 2 Weeks:**
- Target: waiting on payment terms, launch tower planning, supply chain planning
- Sprouts: Q3 locked, on secondary placement
- Multiple retailer activations in flight

**Next 2 Weeks:**
- Target: Rnd 1 tower designs, EDI setup, mock PO, Roundel activation
- Sprouts: May endcap goes live
- VS / Wegmans: May endcap activations

---

## JV · Manufacturing (1 objective)

### Supply Chain (JV) — Behind
**Lead:** Abid / Salim | **Target:** First production run by Feb 15; +100bps gross margin by 6/30

**Last 2 Weeks:**
- Two trials with Active conducted — taste profile still different
- Equipment problems encountered, being addressed
- 90% of gift items shipped
- New 3-pack, 6-pack, and 24-pack in progress

**Next 2 Weeks:**
- Modify equipment and run pilot
- Continue pushing county for permit
- Finalize 3-pack and 24-pack design and price — release PO
- Drop test 6-pack boxes

---

## Technical Appendix

### Data Transformation Logic

1. **Source:** `OKR Tracker.xlsx` (two sheets)
   - **OKR Tracker** sheet: 9 objectives across rows 4-12, bi-weekly commentary in columns G-Z (alternating "Last 2 weeks" / "Next 2 weeks"), date headers start 2026-02-16 with 14-day increments
   - **wip - performance summary** sheet: 34 key results with Type (Milestone/Quantitative), Target, Current Value, Status

2. **Wide-to-Long Transformation:** Commentary columns converted from 10 bi-weekly period pairs into a long-form historical log (52 entries). Latest non-empty pair selected by walking right-to-left across columns.

3. **Sheet Mapping:** Join on Function + Objective text. OKR Tracker provides status + narrative; performance summary provides KR-level breakdown.

4. **Status Logic:**
   - "On Track" → green indicator
   - "Behind" → amber indicator
   - "At Risk" → red indicator with pulse animation

5. **Output Files:**
   - `04_OUTPUT_FINAL/04a_SCRIPTS/OKR_Visualizer_v1.py` — extraction + transformation script
   - `04_OUTPUT_FINAL/04c_VIZ/okr_tracker.html` — visual dashboard (Dose V1 palette)
   - `04_OUTPUT_FINAL/04c_VIZ/okr_data.json` — structured data export
