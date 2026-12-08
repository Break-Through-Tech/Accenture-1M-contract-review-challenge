# Contract review pipeline: val (84 contracts)

Contracts run through the pipeline: **84**. Input is raw contract text; clauses are found by the transformer classifier, not by annotators, so classifier misses and false alarms are included. No reviewer party given, so one-sided terms are read against the reviewer.

## How the contract score and priority work

- Level points: High 3, Medium 2, Low 1, not detected 0, times a clause weight (our judgment of cost if missed, not an Accenture rule):
  tier 1 = 3 (Cap on Liability, IP Ownership Assignment, Change of Control), tier 2 = 2 (Termination for Convenience, Exclusivity), tier 3 = 1 (Anti-Assignment).
- Score = points / maximum, as 0-100.
- **Critical**: High clauses in two or more tier-1 categories. **High**: any other High clause, including a single tier-1 High. **Needs human read**: no High found but fewer than 3 of 6 categories detected (a placeholder cut-off). **Medium**: no High, at least one Medium. **Low**: every detected clause is Low.
- The score orders contracts inside a priority; ties break on the number of High clauses.
- A category that was not detected adds 0, never a Low point, so missing is not read as safe.

## Priority distribution

| Priority | Contracts |
|---|---|
| Critical | 6 |
| High | 48 |
| Needs human read | 23 |
| Medium | 7 |
| Low | 0 |

## Review first: top 10

| Rank | Contract | Priority | Score | High | Medium | Low | Not detected | Drivers |
|---|---|---|---|---|---|---|---|---|
| 1 | PhasebioPharmaceuticalsInc_20200330_10-K_EX-10.21... | Critical | 86 | 5 | 0 | 1 | 0 | Change of Control (High); IP Ownership Assignment (High); Exclusivity (High) |
| 2 | DigitalCinemaDestinationsCorp_20111220_S-1_EX-10.... | Critical | 79 | 4 | 1 | 0 | 1 | Change of Control (High); IP Ownership Assignment (High); Exclusivity (High) |
| 3 | ParatekPharmaceuticalsInc_20170505_10-KA_EX-10.29... | Critical | 76 | 3 | 2 | 0 | 1 | Change of Control (High); IP Ownership Assignment (High); Termination for Convenience (High) |
| 4 | NlsPharmaceuticsLtd_20200228_F-1_EX-10.14_1202904... | Critical | 74 | 4 | 0 | 1 | 1 | Change of Control (High); Cap on Liability (High); Exclusivity (High) |
| 5 | Magenta Therapeutics, Inc. - Master Development a... | Critical | 69 | 3 | 1 | 1 | 1 | Change of Control (High); IP Ownership Assignment (High); Termination for Convenience (High) |
| 6 | MANUFACTURERSSERVICESLTD_06_05_2000-EX-10.14-OUTS... | Critical | 52 | 2 | 1 | 1 | 2 | Change of Control (High); Cap on Liability (High) |
| 7 | KINGPHARMACEUTICALSINC_08_09_2006-EX-10.1-PROMOTI... | High | 71 | 2 | 3 | 1 | 0 | Change of Control (High); IP Ownership Assignment (Medium); Cap on Liability (Medium) |
| 8 | HEALTHGATEDATACORP_11_24_1999-EX-10.1-HOSTING AND... | High | 69 | 2 | 3 | 0 | 1 | Change of Control (High); Termination for Convenience (High); IP Ownership Assignment (Medium) |
| 9 | Array BioPharma Inc. - LICENSE, DEVELOPMENT AND C... | High | 67 | 2 | 2 | 1 | 1 | Change of Control (High); Exclusivity (High); IP Ownership Assignment (Medium) |
| 10 | WaterNowInc_20191120_10-Q_EX-10.12_11900227_EX-10... | High | 62 | 2 | 2 | 1 | 1 | Change of Control (High); Exclusivity (High); IP Ownership Assignment (Medium) |

- Clause levels come from sentences the evidence step picked inside the flagged chunks; `EVIDENCE.none` means the classifier flagged a category but no sentence had the rule's cue words.
## Limits

- Rule levels over-flag (15 of 16 disagreements with the reviewer were rules rating riskier), so Critical and High are triage signals, not verdicts.
- Weights and the detection cut-off are team judgment; confirm with the advisor when possible.


## Clause detail

### 1. PhasebioPharmaceuticalsInc_20200330_10-K_EX-10.21_12086810_EX-10.21_Development Agreement

Priority **Critical**, score 86.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | High | `EXC-H1` | The reviewer is locked in with no minimums, performance conditions or exit. | During the applicable Exclusive Period, SFJ shall not, and shall cause its Affiliates not to, either by itself or through a Third Party, conduct human clinical trials of, or sell, offer for sale or have sold: |
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with 0 days' notice (under 60 days). | SFJ may terminate this Agreement at any time in the event of a Material Adverse Event immediately upon written notice to PB. |
| Change of Control | High | `COC-H1` | The other party can terminate, or its consent is needed, on a change of control. | SFJ may, in its sole discretion, terminate this Agreement in its entirety at any time following a Change of Control of PB that occurs prior to the date of payment by PB of the final Approval Payment. |
| Anti-Assignment | High | `ASG-H2` | The reviewer needs consent that can be withheld at the other party's sole discretion. | Notwithstanding any of the foregoing, without the consent of PB, which consent may be withheld in PB's sole discretion, SFJ shall not sell, assign, sublicense or otherwise transfer this Agreement to an entity whose primary business is the development or commercialization of pharmaceutical or biotech... |
| IP Ownership Assignment | High | `IP-H1` | The other party owns all work product, including existing IP of the reviewer. | SFJ shall, and hereby does, assign to MedImmune and will cause each of its officers, directors, employees and Affiliates, and its and their respective Permitted Third Parties, to assign to MedImmune all right, title and interest in and to all (i) AstraZeneca Product Improvements that are conceived, ... |
| Cap on Liability | Low | `CAP-L2` | Both parties exclude indirect or consequential damages and no cap is set; this is standard. | Each Party expressly waives and foregoes any right to consequential, punitive, special, exemplary or similar damages or lost profits. |

Not detected (Unknown, not Low): none.

### 2. DigitalCinemaDestinationsCorp_20111220_S-1_EX-10.10_7346719_EX-10.10_Affiliate Agreement

Priority **Critical**, score 79.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | High | `EXC-H1` | The reviewer is locked in with no minimums, performance conditions or exit. | Additionally, the service will not contain any material that depicts or advertises products competitive to the Beverage Agreement (except as an incidental product placement in content not created by NCM). |
| Change of Control | High | `COC-H1` | The other party can terminate, or its consent is needed, on a change of control. | For the purposes of this Agreement, any change of control, merger, consolidation, or acquisition of all or substantially all of the assets of Network Affiliate (collectively, a "Change of Control") shall be deemed an assignment. |
| Anti-Assignment | High | `ASG-H1` | Assignment is banned outright. | This Agreement shall not be assignable by either party unless the assignee expressly assumes in writing the obligations of the assignor hereunder. |
| IP Ownership Assignment | High | `IP-H2` | The other party owns all rights with no reservation of the reviewer's existing IP. | Any and all data, information, and material created, conceived, reduced to practice, or developed by or on behalf of either Party, whether alone, in connection with the other Party or any third party, including, without limitation, written works, processes, methods, inventions, discoveries, software... |
| Cap on Liability | Medium | `CAP-M3` | A cap exists but is not stated as a number of months of fees, so it cannot be compared with 12 months. | (b) EXCEPT IN CONNECTION WITH A BREACH OF ARTICLE XIV HEREUNDER, AND WITH THE EXCEPTION OF THE INDEMNIFICATION OBLIGATIONS OF THE PARTIES UNDER ARTICLE X, THE AGGREGATE TOTAL LIABILITY OF EITHER PARTY TO THE OTHER PARTY AND TO ALL OTHER PERSONS AND ENTITIES UNDER THIS AGREEMENT SHALL UNDER NO CIRCUM... |

Not detected (Unknown, not Low): Termination for Convenience.

### 3. ParatekPharmaceuticalsInc_20170505_10-KA_EX-10.29_10323872_EX-10.29_Outsourcing Agreement

Priority **Critical**, score 76.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with no notice period stated (under 60 days). | This Agreement is effective as of the Effective Date and will expire in accordance with Section 2.1, unless, upon the occurrence of any of the following events, this Agreement is earlier terminated in accordance with this Section 18.1: |
| Change of Control | High | `COC-H1` | The other party can terminate, or its consent is needed, on a change of control. | Customer shall be entitled to assign this Agreement, in whole or in part, to any person without the consent of Supplier, provided that (i) such person acquires all, or substantially all, of Customer's business or assets with respect to the Product, whether through merger or otherwise; |
| Anti-Assignment | Medium | `ASG-M3` | Assignment needs consent; the clause does not say it cannot be withheld freely. | Supplier shall retain exclusive control over Customer Materials and shall not transfer any portion of them to any Third Party without the prior written consent of Customer. |
| IP Ownership Assignment | High | `IP-H2` | The other party owns all rights with no reservation of the reviewer's existing IP. | With respect to any ideas, innovations, Improvements or inventions (whether patentable or non-patentable) developed by Supplier during the Term of this Agreement and [* * *], the Parties agree that, as between Customer and Supplier, Customer shall own all Rights to such Inventions and may obtain pat... |
| Cap on Liability | Medium | `CAP-M5` | Only the other party is shielded from some damages, but no monetary cap is stated. | b) EXCEPT AS SET FORTH BELOW IN THIS SECTION 13.4(b), IN NO EVENT WILL SUPPLIER'S LIABILITY, [* * *], BE GREATER THAN, PER CLAIM OR SERIES OF CLAIMS ARISING FROM THE SAME CAUSE OF ACTION, [* * *]. |

Not detected (Unknown, not Low): Exclusivity.

### 4. NlsPharmaceuticsLtd_20200228_F-1_EX-10.14_12029046_EX-10.14_Development Agreement

Priority **Critical**, score 74.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | High | `EXC-H1` | The reviewer is locked in with no minimums, performance conditions or exit. | Grant of rights Subject to the conditions and limitations set forth in this Agreement, the Licensor hereby grants to the Licensee, and the Licensee hereby accepts, (i) an exclusive, fee-bearing, non-transferable distribution right of the Licensed Product in the Territory during the Term (the "Distri... |
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with 0 days' notice (under 60 days). | Termination for Change of Control In the event of a Change of Control of the Licensee, the Agreement may be terminated by Licensor with immediate effect without any compensation to Licensee or to any other parties. |
| Change of Control | High | `COC-H1` | The other party can terminate, or its consent is needed, on a change of control. | Termination for Change of Control In the event of a Change of Control of the Licensee, the Agreement may be terminated by Licensor with immediate effect without any compensation to Licensee or to any other parties. |
| Anti-Assignment | Low | `ASG-L1` | Assignment is free to affiliates or merger successors. | No Assignment This Agreement may not be assigned or otherwise transferred, nor may any right or obligations hereunder be assigned or transferred, by either Party without the prior written consent of the other Party; provided, however, that Licensor may, without such consent, assign this Agreement an... |
| Cap on Liability | High | `CAP-H2` | A cap on liability protects only the other party, leaving the reviewer exposed. | Indemnities by the Licensor Without prejudice to any other provision of this Agreement, the Licensor shall indemnify, defend and hold harmless the Licensee from and against all liabilities, claims, demands, obligations, fines, penalties, judgements, losses or damages whatsoever (including without li... |

Not detected (Unknown, not Low): IP Ownership Assignment.

### 5. Magenta Therapeutics, Inc. - Master Development and Manufacturing Agreement

Priority **Critical**, score 69.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with no notice period stated (under 60 days). | Notwithstanding the foregoing, each Project Plan may have separate term and termination provisions, so long as the term of any Project Plan does not extend beyond the Initial Term or a subsequent Renewal Term. |
| Change of Control | High | `COC-H1` | The other party can terminate, or its consent is needed, on a change of control. | Bachem will not assign this Agreement without the prior written consent of Magenta, and any purported assignment in contravention of this Section 15.2 shall be null and void; provided, however, that either Party may assign this Agreement in connection with (i) the sale, transfer or other disposition... |
| Anti-Assignment | Medium | `ASG-M3` | Assignment needs consent; the clause does not say it cannot be withheld freely. | Bachem shall not assign, subcontract or delegate any of its rights or obligations under this Agreement without the express prior written authorization of Magenta, provided however, that Bachem may subcontract its rights and obligations hereunder to those subcontractors identified and agreed to by th... |
| IP Ownership Assignment | High | `IP-H2` | The other party owns all rights with no reservation of the reviewer's existing IP. | Bachem hereby assigns, and agrees to assign, to Magenta all of its right, title and interest to and in any Magenta Developed Intellectual Property, including all related intellectual property rights. |
| Cap on Liability | Low | `CAP-L2` | Both parties exclude indirect or consequential damages and no cap is set; this is standard. | NEITHER PARTY SHALL BE LIABLE, WHETHER BASED ON CONTRACT LAW, TORTS OR ANY OTHER AREA OF LAW, FOR ANY INDIRECT, INCIDENTAL, SPECIAL OR CONSEQUENTIAL DAMAGES ARISING OUT OF OR IN ANY WAY RELATED TO THIS AGREEMENT OR ITS PERFORMANCE AND THE MAXIMUM TOTAL LIABILITY OF EITHER PARTY WHETHER BASED ON 16 |

Not detected (Unknown, not Low): Exclusivity.

### 6. MANUFACTURERSSERVICESLTD_06_05_2000-EX-10.14-OUTSOURCING AGREEMENT

Priority **Critical**, score 52.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Termination for Convenience | Low | `TFC-L1` | Either party can terminate, with 180 days' notice (at least 60). | This Agreement will automatically be renewed for periods of twelve (12) months unless either Party gives six (6) months written notice of its intent to terminate this Agreement. |
| Change of Control | High | `COC-H1` | The other party can terminate, or its consent is needed, on a change of control. | In the case of i to v above, termination may also be effected by serving notice on the liquidator, administrator, acquirer, or receiver, as the case may be. |
| Anti-Assignment | Medium | `ASG-M1` | Assignment needs consent that may not be unreasonably withheld. | MSL may assign or subcontract all or any part of this Agreement to any MSL Related Company with IBM's prior written consent which shall not be unreasonably withheld or delayed. |
| Cap on Liability | High | `CAP-H2` | A cap on liability protects only the other party, leaving the reviewer exposed. | IBM's entire liability and MSL's exclusive remedy for actual damages from cause whatsoever relating to the subject matter of this Agreement will be limited to the amount of $25,000. |

Not detected (Unknown, not Low): IP Ownership Assignment, Exclusivity.

### 7. KINGPHARMACEUTICALSINC_08_09_2006-EX-10.1-PROMOTION AGREEMENT

Priority **High**, score 71.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | Low | `EXC-L2` | Exclusivity is short (6 months) and limited in territory. | (a) Depomed agrees to grant and hereby grants to King an exclusive option (exercisable at King's sole discretion by providing written notice of intent at any time, but in no event later than 180 days after the Effective Date) to obtain an exclusive license in the Territory to certain of Depomed's pr... |
| Termination for Convenience | Medium | `TFC-M2` | Only the other party can terminate, but with 60 days' notice (at least 60). | Any Force Majeure Event of the type described in Section 16.7 affecting a party hereunder shall entitle the other party hereto, at any time after the expiry of the period of six months specified therein and upon sixty days written notice given after such six month period (such notice being, null and... |
| Change of Control | High | `COC-H1` | The other party can terminate, or its consent is needed, on a change of control. | Notwithstanding the foregoing, a party may transfer, assign or delegate its rights and obligations under this Agreement without consent to (a) an Affiliate or (b) a successor to all or substantially all of its business or assets of the assigning party to which this Agreement relates, whether by sale... |
| Anti-Assignment | High | `ASG-H2` | The reviewer needs consent that can be withheld at the other party's sole discretion. | Except pursuant to Section 16.9 or in connection with the use of Third Party Sales Representatives, King shall not assign, subcontract or otherwise transfer or delegate any of its rights or obligations under this Agreement without the express written consent of Depomed, which consent may be withheld... |
| IP Ownership Assignment | Medium | `IP-M0.default` | No ownership transfer could be read; review manually. | Except as expressly set forth herein, nothing contained herein shall be deemed to grant King, by implication, a license or other right or interest in any patent, trademark or other similar property of Depomed or its Affiliates, except as may be necessary for King to Promote the Product pursuant to t... |
| Cap on Liability | Medium | `CAP-M5` | Only the other party is shielded from some damages, but no monetary cap is stated. | NEITHER KING NOR DEPOMED (WHICH FOR THE PURPOSES OF THIS SECTION 11.2 SHALL INCLUDE THEIR RESPECTIVE AFFILIATES, DIRECTORS, OFFICERS, EMPLOYEES AND AGENTS) SHALL HAVE ANY LIABILITY TO THE OTHER FOR ANY PUNITIVE DAMAGES, SPECIAL, INCIDENTAL, CONSEQUENTIAL OR INDIRECT DAMAGES, RELATING TO OR ARISING F... |

Not detected (Unknown, not Low): none.

### 8. HEALTHGATEDATACORP_11_24_1999-EX-10.1-HOSTING AND MANAGEMENT AGREEMENT (1)

Priority **High**, score 69.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with no notice period stated (under 60 days). | The period of liaison will commence as soon as notice has been given of termination of this Agreement, and will continue for a maximum period of 3 months after termination; |
| Change of Control | High | `COC-H1` | The other party can terminate, or its consent is needed, on a change of control. | If there is a change in Control of the first party, the second party may, entirely at their own option and without thereby becoming liable for any costs or losses which the first party or its holding company or any company in which it may hold shares may suffer as a result terminate the Agreement by... |
| Anti-Assignment | Medium | `ASG-M3` | Assignment needs consent; the clause does not say it cannot be withheld freely. | HealthGate shall not transfer or assign the whole or any part of this Agreement without the prior written consent of the Publishers. |
| IP Ownership Assignment | Medium | `IP-M0.default` | No ownership transfer could be read; review manually. | The copyright and any and all other intellectual property in any report, financial specification documentation and information, and usage statistics on whatever media, prepared or to be created by HealthGate pursuant to this Agreement shall be the property of the Publishers notwithstanding terminati... |
| Cap on Liability | Medium | `CAP-M5` | Only the other party is shielded from some damages, but no monetary cap is stated. | (b) Patent Indemnity - HealthGate and the Publishers each agree to indemnify, defend and hold harmless the other from any and all claims, actions, damages, liabilities, costs and expenses, including reasonable attorneys' fees and expenses, arising out of any claims of infringement of any patent, or ... |

Not detected (Unknown, not Low): Exclusivity.

### 9. Array BioPharma Inc. - LICENSE, DEVELOPMENT AND COMMERCIALIZATION AGREEMENT

Priority **High**, score 67.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | High | `EXC-H1` | The reviewer is locked in with no minimums, performance conditions or exit. | Subject to the terms and conditions of this Agreement, Array hereby grants to Ono an exclusive license, with the right to grant sublicenses and appoint distributors as provided in Section 2.2, under the Array Patents, Array Know-How and Array's interests in the Joint Patents and Joint Know-How to Co... |
| Change of Control | High | `COC-H1` | The other party can terminate, or its consent is needed, on a change of control. | For clarity, it is understood and agreed that (w) nothing in this Section 4.5 shall prevent Array from supplying Third Parties with Binimetinib, Encorafenib or Products for use by such Third Party in Combination Studies so long as such Combination Studies are not Local Studies, (x) in the event Arra... |
| Anti-Assignment | Low | `ASG-L1` | Assignment is free to affiliates or merger successors. | This Agreement may not be assigned by either Party to any Third Party without the written consent of the other Party hereto; except either Party may assign this Agreement without the other Party's consent to an entity that acquires substantially all of the business or assets of the assigning Party, ... |
| IP Ownership Assignment | Medium | `IP-M0.default` | No ownership transfer could be read; review manually. | (a) Title to all know-how, inventions and other intellectual property made solely by Ono personnel (or that of any Affiliate) in connection with this Agreement shall be owned by Ono (or its respective Affiliate). |
| Cap on Liability | Medium | `CAP-M5` | Only the other party is shielded from some damages, but no monetary cap is stated. | UNLESS EXPRESSLY PROVIDED HEREUNDER, IN NO EVENT SHALL EITHER PARTY OR ANY OF ITS RESPECTIVE AFFILIATES AND THEIR RESPECTIVE OFFICERS, DIRECTORS AND EMPLOYEES BE LIABLE UNDER THIS AGREEMENT FOR SPECIAL, INDIRECT, PUNITIVE, INCIDENTAL OR CONSEQUENTIAL DAMAGES SUFFERED BY THE OTHER PARTY UNDER THIS AG... |

Not detected (Unknown, not Low): Termination for Convenience.

### 10. WaterNowInc_20191120_10-Q_EX-10.12_11900227_EX-10.12_Distributor Agreement

Priority **High**, score 62.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | High | `EXC-H1` | The reviewer is locked in with no minimums, performance conditions or exit. | If Hydraspin desires to enter a new territory in the United States, Hydraspin will offer Distributor the first opportunity to become the exclusive distributor for the new territory. |
| Change of Control | High | `COC-H1` | The other party can terminate, or its consent is needed, on a change of control. | (b) If termination is the result of a Change of Control, Distributor shall be entitled to receive a onetime payment, within three (3) business days of the effective date of the Change of Control, equal to the greater of the following 1) the aggregate amount of the Distributor Share received during t... |
| Anti-Assignment | Medium | `ASG-M1` | Assignment needs consent that may not be unreasonably withheld. | Neither Party may assign any right, or delegate any duty under this Agreement, in whole or in part, without the prior written consent of the other Party, which shall not be unreasonably withheld or delayed. |
| IP Ownership Assignment | Medium | `IP-M1` | The other party owns the deliverables, but the reviewer keeps background IP or gets a license. | Except for the limited rights expressly granted herein by Hydraspin to Distributor, nothing in this Agreement will serve to transfer to Distributor any patent, copyright, trademark or other intellectual property rights in or to any Product, the Marks, or other intellectual property owned or claimed ... |
| Cap on Liability | Low | `CAP-L2` | Both parties exclude indirect or consequential damages and no cap is set; this is standard. | The arbitrator shall not award any Party punitive, exemplary, multiplied or consequential damages, and each Party hereby irrevocably waives any right to seek such damages in arbitration or in judicial proceedings. |

Not detected (Unknown, not Low): Termination for Convenience.

### 11. BERKELEYLIGHTS,INC_06_26_2020-EX-10.12-COLLABORATION AGREEMENT

Priority **High**, score 60.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | High | `EXC-H1` | The reviewer is locked in with no minimums, performance conditions or exit. | For clarity, such obligation shall not prohibit or limit Ginkgo from entering into generally exclusive relationships with Third Parties (e.g., [***]). |
| Change of Control | Low | `COC-L1` | A change of control requires notice only. | Notwithstanding the foregoing, in the event that a Change in Control of an existing (as of the Effective Date or at any time during the Term) Third Party BLI customer results in such customer being controlled [***] following the date such Third Party became a BLI customer, BLI shall promptly notify ... |
| Anti-Assignment | Low | `ASG-L1` | Assignment is free to affiliates or merger successors. | Neither Party may assign or otherwise transfer this Agreement or any rights hereunder, without the prior written consent of the other Party; provided that either Party may assign or otherwise transfer this Agreement or any rights hereunder (a) to a wholly-owned subsidiary of such Party or (b) in con... |
| IP Ownership Assignment | High | `IP-H2` | The other party owns all rights with no reservation of the reviewer's existing IP. | In no event shall Ginkgo, and Ginkgo shall cause its Affiliates to not, file any patent applications covering (or support existing patent applications covering) the [***] and, in the event Ginkgo (or its Affiliates) do file one or more of such patent applications, Ginkgo will and hereby does assign,... |
| Cap on Liability | Medium | `CAP-M2` | Cap has broad exceptions (gross negligence, willful misconduct, fraud, indemnification, confidentiality). | TO THE GREATEST EXTENT PERMITTED UNDER APPLICABLE LAW, IN NO EVENT WILL A PARTY'S AGGREGATE LIABILITY (ABOVE AMOUNTS ACTUALLY PAID OR REIMBURSED BY SUCH PARTY'S INSURER (TO THE EXTENT NOT SELF-INSURED)) FOR A CLAIM ARISING OUT OF OR RELATED TO THIS AGREEMENT UNDER ANY LEGAL OR EQUITABLE THEORY, INCL... |

Not detected (Unknown, not Low): Termination for Convenience.

### 12. IpassInc_20181203_8-K_EX-99.1_11445874_EX-99.1_Reseller Agreement

Priority **High**, score 57.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | Medium | `EVIDENCE.none` | The classifier found this clause, but no sentence in the flagged text has the words the rules read, so it cannot be rated; Medium until someone reads the passage. | chars 0-2454 |
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with 30 days' notice (under 60 days). | If either party materially breaches this Agreement or terms or conditions within this Agreement, and such breach is not cured within thirty (30) days after written notice is given to the breaching party, then the other party may, by giving written notice to the breaching party, terminate this Agreem... |
| Anti-Assignment | Medium | `ASG-M3` | Assignment needs consent; the clause does not say it cannot be withheld freely. | 12.3 Channel Partner may not assign the Agreement, the use of any Licensed Software or Services or its rights and obligations under the Agreement without the prior written consent of iPass. |
| IP Ownership Assignment | Medium | `IP-M0.default` | No ownership transfer could be read; review manually. | 5.2 As between the parties, iPass and/or its suppliers will retain all title, copyright and other proprietary and intellectual property rights in and to the Service, the Server Software and Licensed Software, and any other technology, services, or materials that iPass may provide to Channel Partner ... |
| Cap on Liability | Medium | `CAP-M5` | Only the other party is shielded from some damages, but no monetary cap is stated. | TO THE MAXIMUM EXTENT PERMITTED BY APPLICABLE LAW, IN NO EVENT SHALL CHANNEL PARTNER, IPASS OR ITS SUPPLIERS BE LIABLE FOR ANY SPECIAL, INCIDENTAL OR CONSEQUENTIAL DAMAGES, OR FOR INTERRUPTED COMMUNICATIONS, LOST DATA OR LOST PROFITS, ARISING OUT OF OR IN CONNECTION WITH THE SERVICE. |

Not detected (Unknown, not Low): Change of Control.

### 13. SENMIAOTECHNOLOGYLTD_02_19_2019-EX-10.5-Collaboration Agreement

Priority **High**, score 55.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with no notice period stated (under 60 days). | This Agreement shall terminate as of the date of termination specified in the notice of termination. |
| Change of Control | Medium | `EVIDENCE.none` | The classifier found this clause, but no sentence in the flagged text has the words the rules read, so it cannot be rated; Medium until someone reads the passage. | chars 28588-31142 |
| Anti-Assignment | Medium | `ASG-M3` | Assignment needs consent; the clause does not say it cannot be withheld freely. | Transfer During the term of this Agreement, neither party may assign, or transfer its rights and obligations under this Agreement in whole or in part, without the prior written consent of the other party. |
| Cap on Liability | High | `CAP-H2` | A cap on liability protects only the other party, leaving the reviewer exposed. | 10.3.5 Violating Article 3.2.4 for the following reasons: The actual use of a leased vehicle is inconsistent with the purpose as agreed in the Financial Leasing Agreement, or although the actual use of the leased vehicle is consistent with the purpose as agreed in the Financial Leasing Agreement, th... |

Not detected (Unknown, not Low): IP Ownership Assignment, Exclusivity.

### 14. LejuHoldingsLtd_20140121_DRS (on F-1)_EX-10.26_8473102_EX-10.26_Content License Agreement1

Priority **High**, score 52.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | High | `EXC-H1` | The reviewer is locked in with no minimums, performance conditions or exit. | (a) Subject to the terms and conditions of this Agreement, Licensor hereby grants to Licensee, and Licensee hereby accepts from Licensor, an exclusive, non-transferable (except as set forth in Section 10.7) and non-sublicensable (except as provided in Section 2.1(c)) license to use the Licensed Doma... |
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with no notice period stated (under 60 days). | (a) Upon termination (but not expiration) of this Agreement for any reason, Licensee shall be entitled to use the Licensed Domain Names and Licensed Content for a limited period of time, not to exceed ninety (90) days, during which it shall diligently work to transition to another solution. |
| Change of Control | High | `COC-H1` | The other party can terminate, or its consent is needed, on a change of control. | Licensor may terminate this Agreement by providing prior written notice to Licensee upon the occurrence of a Change of Control. |
| Anti-Assignment | Low | `ASG-L1` | Assignment is free to affiliates or merger successors. | This Agreement and any rights or authority granted hereunder shall not be assigned or transferred by either Party, including by operation of law, merger or otherwise, without the express written consent of the other Party, provided that Licensor may assign this Agreement without consent to any of it... |

Not detected (Unknown, not Low): Cap on Liability, IP Ownership Assignment.

### 15. MorganStanleyDirectLendingFund_20191119_10-12GA_EX-10.5_11898508_EX-10.5_Trademark License Agreement

Priority **High**, score 52.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | Medium | `EXC-M1` | Exclusivity binds the reviewer but has performance conditions or an exit. | Licensee may sublicense its rights under Section 1.1 solely to a current or future wholly owned subsidiary of Licensee, and then only with the prior written consent of Licensor (which shall not be unreasonably withheld), provided that any such sublicense shall terminate automatically, with no need f... |
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with 30 days' notice (under 60 days). | Further, Licensor may terminate this Agreement, effective upon written notice, at any time after 30 days from the date that Licensee notifies Licensor that the Investment Advisory Agreement has terminated or is not being renewed. |
| Anti-Assignment | High | `ASG-H2` | The reviewer needs consent that can be withheld at the other party's sole discretion. | Licensee may not assign, transfer, pledge, mortgage or otherwise encumber this Agreement or its right to use the Brand (or assume this Agreement in bankruptcy), in whole or in part, without the prior written consent of Licensor in its sole discretion, except for an assignment outside of bankruptcy t... |
| IP Ownership Assignment | Medium | `EVIDENCE.none` | The classifier found this clause, but no sentence in the flagged text has the words the rules read, so it cannot be rated; Medium until someone reads the passage. | chars 2023-4343 |
| Cap on Liability | Low | `CAP-L2` | Both parties exclude indirect or consequential damages and no cap is set; this is standard. | EXCEPT WITH RESPECT TO LICENSEE'S INDEMNIFICATION OBLIGATIONS UNDER SECTION 7, NEITHER PARTY WILL BE LIABLE TO THE OTHER PARTY FOR SPECIAL, INDIRECT, CONSEQUENTIAL, EXEMPLARY, PUNITIVE OR INCIDENTAL DAMAGES (INCLUDING LOST PROFITS OR GOODWILL, BUSINESS 3 |

Not detected (Unknown, not Low): Change of Control.

### 16. Microgenics Corporation - Collaborative Development and Commercialization Agreement

Priority **High**, score 52.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | High | `EXC-H1` | The reviewer is locked in with no minimums, performance conditions or exit. | Upon successful completion of the Development and Manufacturing Phase and upon receipt of the applicable Regulatory Approval in a given country in the Territory required in order to sell the Assay in such country, Microgenics shall use Commercially Reasonable Efforts to exclusively commercialize and... |
| Anti-Assignment | Low | `ASG-L1` | Assignment is free to affiliates or merger successors. | Neither Party may assign this Agreement to a Third Party unless both Parties have agreed to such assignment in a writing signed by an authorized representative of each Party hereto; provided, however, that upon providing written notice, (i) either Party may, without the other Party's consent, assign... |
| IP Ownership Assignment | High | `IP-H1` | The other party owns all work product, including existing IP of the reviewer. | Achaogen shall own all discoveries and inventions made by one or both of the Parties as part of the Research Program, whether or not patentable, relating (i) solely to Plazomicin, the Achaogen Patents, the Achaogen Know-How, and Achaogen Materials or (ii) [***] (each of (i) and (ii), "Achaogen Inven... |
| Cap on Liability | Medium | `CAP-M3` | A cap exists but is not stated as a number of months of fees, so it cannot be compared with 12 months. | EXCEPT WITH RESPECT TO DAMAGES THAT ARISE DUE TO A PARTY'S BREACH OF CONFIDENTIALITY (ARTICLE 12) OR INDEMNIFICATION OBLIGATIONS (ARTICLE 11), THE LIABILITY OF EITHER PARTY UNDER THIS AGREEMENT (WHETHER BY REASON OF BREACH OF CONTRACT, TORT, OR OTHERWISE) WITH RESPECT TO A GIVEN CLAIM SHALL NOT EXCE... |

Not detected (Unknown, not Low): Change of Control, Termination for Convenience.

### 17. BICYCLETHERAPEUTICSPLC_03_10_2020-EX-10.11-SERVICE AGREEMENT

Priority **High**, score 50.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with no notice period stated (under 60 days). | For the further avoidance of doubt, if the Company elects to make a Payment in Lieu after notice of termination has been given by you, this will not constitute a termination by the Company without Cause for the purposes of paragraphs 11.7 and 11.8 below. |
| Change of Control | High | `COC-H1` | The other party can terminate, or its consent is needed, on a change of control. | Severance Pay and Benefits Upon Termination by the Company without Cause or by the Executive for Good Reason Within the Change in Control Period |
| IP Ownership Assignment | Medium | `IP-M0.default` | No ownership transfer could be read; review manually. | Insofar as such IPRs do not vest automatically by operation of law or under this Agreement, the Consultant holds legal title in these rights and inventions on trust for the Company. |

Not detected (Unknown, not Low): Cap on Liability, Exclusivity, Anti-Assignment.

### 18. AzulSa_20170303_F-1A_EX-10.3_9943903_EX-10.3_Maintenance Agreement1

Priority **High**, score 48.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with no notice period stated (under 60 days). | 16.6.1 Upon the End Date and without prejudice to any right that either Party may have at Law and/or under this Agreement [notably as perClause 13 ("Security Deposit")], the termination and/or expiry of the Agreement shall have the following consequences: |
| Change of Control | Medium | `COC-M4` | A change of control needs consent that may not be unreasonably withheld. | Consequently either this Agreement or any of the respective rights or obligations of the Parties hereunder may be assigned or otherwise transferred, in whole or in part, in any form whatsoever (including by way of change of Control), by either Party subject to the prior written consent of the other ... |
| Anti-Assignment | Medium | `ASG-M0.default` | No assignment restriction could be read; review manually. | Execution version This Agreement shall be binding on the successors and permitted assignees of the Parties hereto. |
| Cap on Liability | Medium | `CAP-M5` | Only the other party is shielded from some damages, but no monetary cap is stated. | Execution version CONFIDENTIAL TREATMENT REQUESTED OF THE REPAIRER FOR DEATH OR PERSONAL INJURY ARISING OUT OF NEGLIGENCE OR MISCONDUCT,, OR FOR ANY OTHER LIABILITY WHICH CANNOT BE EXCLUDED OR LIMITED BY LAW. |

Not detected (Unknown, not Low): IP Ownership Assignment, Exclusivity.

### 19. ArtaraTherapeuticsInc_20200110_8-K_EX-10.5_11943350_EX-10.5_License Agreement

Priority **High**, score 48.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with 30 days' notice (under 60 days). | This Agreement may be terminated by ArTara upon thirty (30) days prior written notice to University. |
| Anti-Assignment | Medium | `ASG-M3` | Assignment needs consent; the clause does not say it cannot be withheld freely. | No Party may assign any rights under this Agreement or delegate any duties hereunder without the prior written consent of the other Party. |
| IP Ownership Assignment | Medium | `IP-M0.default` | No ownership transfer could be read; review manually. | All intellectual property or patentable inventions arising out of or in connection with the Project which is discovered or invented solely by the University and/or Principal Investigator shall be the exclusive property of the University ("University Intellectual Property"). |
| Cap on Liability | Medium | `CAP-M5` | Only the other party is shielded from some damages, but no monetary cap is stated. | To the extent permitted by law, ArTara agrees to defend, indemnify and hold the University of Iowa Research Foundation, the University, the State of Iowa, the University's Board of Regents, their respective affiliates, trustees, officers, directors, faculty, staff, students, successors, assigns, ind... |

Not detected (Unknown, not Low): Change of Control, Exclusivity.

### 20. ImineCorp_20180725_S-1_EX-10.5_11275970_EX-10.5_Distributor Agreement

Priority **High**, score 45.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | High | `EXC-H1` | The reviewer is locked in with no minimums, performance conditions or exit. | The Distributor shall not, during the term of this Agreement, directly or indirectly market, sell, distribute, solicit orders within the Territory for any products which are competitive with the iMine Products unless JRVS consents thereto in writing in advance, based upon the Distributor's full disc... |
| Termination for Convenience | Low | `TFC-L1` | Either party can terminate, with 90 days' notice (at least 60). | This Agreement may be terminated by either party for any reason or no reason, whether or not extended beyond the initial term, by giving the other party written notice ninety (90) days in advance. |
| Anti-Assignment | Medium | `ASG-M3` | Assignment needs consent; the clause does not say it cannot be withheld freely. | The Distributor shall not assign any of its rights, obligations or privileges (by operation of law or otherwise) hereunder without the prior written consent of JRVS. |
| Cap on Liability | High | `CAP-H2` | A cap on liability protects only the other party, leaving the reviewer exposed. | IN NO EVENT SHALL JRVS'S LIABILITY ARISING OUT OF THIS AGREEMENT EXCEED THE AMOUNT RECEIVED BY JRVS FROM THE DISTRIBUTOR HEREUNDER FOR THE PRODUCT GIVING RISE TO THE LIABILITY. |

Not detected (Unknown, not Low): IP Ownership Assignment, Change of Control.

### 21. SightLife Surgical, Inc. - STRATEGIC SALES _ MARKETING AGREEMENT

Priority **High**, score 43.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | High | `EXC-H1` | The reviewer is locked in with no minimums, performance conditions or exit. | Exclusivity: Surgical shall not promote, market or sell any products for any third party during the Term, which directly or indirectly compete with the Product. |
| Anti-Assignment | High | `ASG-H2` | The reviewer needs consent that can be withheld at the other party's sole discretion. | Surgical shall not assign this Agreement or any of its rights or privileges without the prior written consent of Imprimis, which consent Imprimis may grant or withhold in its sole discretion. |
| IP Ownership Assignment | High | `IP-H2` | The other party owns all rights with no reservation of the reviewer's existing IP. | If and to the extent that any Work Product is found as a matter of law not to be a "work made for hire" within the meaning of the Act, Surgical agrees to assign, and by this Agreement and Surgical's signature below, Surgical hereby does assign to Imprimis all right, title and interest in and to Work... |

Not detected (Unknown, not Low): Cap on Liability, Change of Control, Termination for Convenience.

### 22. MidwestEnergyEmissionsCorp_20080604_8-K_EX-10.2_3093976_EX-10.2_Content License Agreement

Priority **High**, score 43.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | High | `EXC-H1` | The reviewer is locked in with no minimums, performance conditions or exit. | In this regard, it is specifically understood and agreed that CONTENT PROVIDER will not during the Term of this Agreement take any action to exploit or otherwise use, reproduce, distribute, transmit and publicly display any of the Content via the internet to Universities and College students in the ... |
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with 10 days' notice (under 60 days). | COMPANY may, in its unfettered discretion, terminate this Agreement at any time after first givingCONTENT PROVIDER ten (10) days advance notice thereof. |
| Cap on Liability | Medium | `CAP-M5` | Only the other party is shielded from some damages, but no monetary cap is stated. | IN NO EVENT WILL CONTENT PROVIDER BE LIABLE TO COMPANY NOR WILL COMPANY BE LIABLE TO CONTENT PROVIDER FOR ANY SPECIAL, INCIDENTAL OR CONSEQUENTIAL DAMAGES, WHETHER BASED ON BREACH OF CONTRACT, TORT (INCLUDING NEGLIGENCE) OR OTHERWISE, WHETHER OR NOT THAT PARTY HAS BEEN ADVISED OF THE POSSIBILITY OF ... |

Not detected (Unknown, not Low): IP Ownership Assignment, Change of Control, Anti-Assignment.

### 23. ACCURAYINC_09_01_2010-EX-10.31-DISTRIBUTOR AGREEMENT

Priority **High**, score 43.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | Medium | `EVIDENCE.none` | The classifier found this clause, but no sentence in the flagged text has the words the rules read, so it cannot be rated; Medium until someone reads the passage. | chars 4126-6616 |
| Termination for Convenience | High | `TFC-H1` | Only the other party can terminate, with no notice period stated (under 60 days). | Unless otherwise agreed in writing by Accuray and Distributor and subject to the termination rights contained in this Agreement, this Agreement shall begin on the Effective Date and shall continue until the termination of the Strategic Alliance Agreement; provided, however, that if a Termination Ele... |
| Anti-Assignment | Medium | `ASG-M3` | Assignment needs consent; the clause does not say it cannot be withheld freely. | Neither this Agreement, nor any of the rights, interests, or obligations under this Agreement may be assigned or delegated, in whole or in part, by operation of law or otherwise, by any party without the prior written consent of the other party, and any such assignment without such prior written con... |
| Cap on Liability | Medium | `CAP-M5` | Only the other party is shielded from some damages, but no monetary cap is stated. | Any limitation of liability under any warranty contained herein shall be an integral part of such warranty, which limits its scope (Section 444, second alternative German Civil Code shall not apply). |

Not detected (Unknown, not Low): IP Ownership Assignment, Change of Control.

### 24. DYNAMEXINC_06_06_1996-EX-10.4-TRANSPORTATION SERVICES AGREEMENT

Priority **High**, score 40.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Exclusivity | High | `EXC-H1` | The reviewer is locked in with no minimums, performance conditions or exit. | 3.9 Dynamex agrees not to provide sameday delivery services for any other provider of next day or multiple day courier services. |
| Anti-Assignment | Medium | `ASG-M3` | Assignment needs consent; the clause does not say it cannot be withheld freely. | 23.1 Neither Party shall sell, assign, subcontract, transfer or dispose of this Agreement or any part thereof, without the prior written consent of the other Party or otherwise enter into an agreement with any other Party for Services contemplated herein. |
| Cap on Liability | High | `CAP-H2` | A cap on liability protects only the other party, leaving the reviewer exposed. | Such liability shall not exceed the other Party's contractual liability to its customers. |

Not detected (Unknown, not Low): IP Ownership Assignment, Change of Control, Termination for Convenience.

### 25. ReedsInc_20191113_10-Q_EX-10.4_11888303_EX-10.4_Development Agreement

Priority **High**, score 40.

| Category | Level | Rule | Why | Evidence |
|---|---|---|---|---|
| Anti-Assignment | Medium | `ASG-M1` | Assignment needs consent that may not be unreasonably withheld. | Company may not assign or transfer its rights or obligations under this Agreement, whether by operation of law, contract or otherwise, without the prior written consent of Reed's, which shall not be unreasonably withheld (it being understood that a purported assignment to a Reed's competitor identif... |
| IP Ownership Assignment | High | `IP-H2` | The other party owns all rights with no reservation of the reviewer's existing IP. | To the extent not a work-for- hire, Company, its employees, subcontractors and agents hereby sell, assign and transfer to Reed's all right, title and interest in and to the Work Product, including without limitation, all rights to Intellectual Property therein. |
| Cap on Liability | Medium | `CAP-M5` | Only the other party is shielded from some damages, but no monetary cap is stated. | Each party will indemnify, defend and hold harmless the other party and its respective directors, officers, members, employees, licensees, agents and independent contractors, from and against any claim or action, liability, damages, and expense, including but not limited to attorney's fees, arising ... |

Not detected (Unknown, not Low): Change of Control, Termination for Convenience, Exclusivity.

Clause detail for the other 59 contracts is in clause_risk.csv.
