# LLM'e giden mesaj: örnekler

Bu dosya, `generator/generate.py`'nin bir doküman üretirken modele gönderdiği mesajı gösteriyor. Güncel kodla (etiketli `required_values` dahil) üretildi.

## Genel yapı

Her doküman için modele iki mesaj gidiyor:

1. **system**: `SYSTEM_PROMPT`, 65 dokümanın hepsinde aynı genel kurallar.
2. **user**: dokümana özel, `make_messages()` tarafından şu sırayla kuruluyor:
    1. Doküman bilgileri: path, type, date, suggested title
    2. `facts`: plandaki işaretçiler ("Facts this document must state")
    3. (varsa) **birebir geçmesi gereken değerler**: `required_values()`; etiketli liste (`- signed for Lagrange by: Martin Kovac`). Kod işaretçileri world.yaml'da çözüp değerleri buraya koyuyor; Kontrol 4 aynı değerleri arıyor.
    4. (varsa) `notes`: "Special instructions (important)"
    5. (varsa) `forbid`: "These strings must NOT appear"
    6. (varsa) `sections`
    7. (varsa) Insurellm şablonu, `<example>` içinde: "yapısını taklit et, içeriğini kopyalama"
    8. En sonda world.yaml, `<world>` içinde (traps bölümü çıkarılmış; cevap anahtarı modele gitmiyor)

world.yaml kısmı yaklaşık 15,933 karakter; user mesajının büyük bölümü bu. Her çağrıda dünyanın tamamı gidiyor, plandan ise sadece o dokümanın girişi.

Model cevabı `GeneratedDoc` şemasında (JSON: `title`, `content`) döndürüyor; kod başına front matter (title, date, type) ekleyip `knowledge-base/<path>` dosyasına yazıyor.

---

## Örnek 1: `company/about.md` (birebir tam mesaj)

Plandaki giriş:

```yaml
  - path: company/about.md
    title: About Lagrange Logistics
    date: 2071-03-01
    template: company/about.md
    facts: [company.name, company.founded, company.founders, company.headquarters, company.ground_office, company.mission, company.headcount_total, "people: Priyanka Nair (CEO)"]
```

Bu dokümanda notes, forbid ve sections yok. `facts` içindeki `"people: Priyanka Nair (CEO)"` parantezli olduğu için kod tarafından çözülmüyor. Zorunlu değerler listesinde sadece `140` var: T8 tuzağının ("Lagrange'da kaç kişi çalışıyor?") tek kaynak dokümanı bu sayfa.

### Mesaj 1: system

```text
You write internal documents for Lagrange Logistics, a fictional Earth–Moon–Mars cargo company.
These documents form a company knowledge base that a chatbot will later be tested on.

Rules:
- State the facts you are given exactly (names, numbers, dates, IDs). Never change them.
- Include ONLY the facts listed for this document. The full world file is reference material:
  do not bring in other facts from it unless they are listed.
- Do not invent new people, clients, prices, dates, numbers or events.
  You may add generic, non-factual prose (process descriptions, polite boilerplate) to make it read naturally.
- Write as if the document date is "today". Never mention events after the document date.
- Tone: serious, corporate, internal documentation. Humour only where the facts themselves are funny.
- Output clean Markdown. Use tables where the facts are tabular.
```

### Mesaj 2: user

```text
Document to write: company/about.md
Document type: company
Document date: 2071-03-01
Suggested title: About Lagrange Logistics

Facts this document must state (keys refer to the world file):
- company.name
- company.founded
- company.founders
- company.headquarters
- company.ground_office
- company.mission
- company.headcount_total
- 'people: Priyanka Nair (CEO)'


These values MUST appear verbatim in the document, each in the role given by its label (same spelling and number format, e.g. '940,000' not '940000'):
- must appear where it fits naturally: 140

Imitate the STRUCTURE and STYLE of this example document from another company. Do not copy its content:

<example>
# About Insurellm

Insurellm was founded by Avery Lancaster in 2015 as an insurance tech startup designed to disrupt an industry in need of innovative products. Its first product was Markellm, the marketplace connecting consumers with insurance providers.

The company experienced rapid growth in its first five years, expanding its product portfolio to include Carllm (auto insurance portal), Homellm (home insurance portal), and Rellm (enterprise reinsurance platform). By 2020, Insurellm had reached a peak of 200 employees with 12 offices across the US.

However, the company underwent a strategic restructuring in 2022-2023 to focus on profitability and sustainable growth. This included consolidating office locations, implementing a remote-first strategy, and streamlining operations. As of 2025, Insurellm operates with a lean, highly efficient team of 32 employees who have built a portfolio of 32 active contracts spanning all eight product lines. The company maintains its San Francisco headquarters along with small satellite offices in key markets including New York, Austin, Chicago, and Denver.

Since the restructuring, Insurellm has continued to innovate, expanding its product suite to eight comprehensive platforms. The company added Lifellm (life insurance), Healthllm (health insurance), Bizllm (commercial insurance), and Claimllm (claims processing) to serve the full spectrum of insurance needs. This strategic expansion has been highly successful, with strong adoption across all new products:

- **Bizllm** quickly gained traction with 7 commercial insurance contracts, including regional carriers and national commercial groups
- **Claimllm** signed 7 contracts ranging from independent adjusting firms to enterprise claims networks
- **Lifellm** secured 6 life insurance clients from small regional providers to major national carriers
- **Healthllm** won 6 health plan contracts including regional insurers and multi-state healthcare alliances

Combined with continued growth in the original product lines (Carllm, Homellm, Markellm, and Rellm), Insurellm now serves clients ranging from regional insurers to global reinsurance partners, demonstrating the company's ability to compete across the entire insurance value chain.
</example>

World file (reference):
<world>
meta:
  version: 0.3-draft
  present_date: 2071-06-30
  currency: credits (cr)
  tone: 'Serious, corporate internal documentation. Humour lives in the details (policies,
    incident names, FAQ answers), never in the writing style.

    '
company:
  name: Lagrange Logistics
  short_name: Lagrange
  founded: 2058
  founders:
  - Ada Kowalczyk
  - Tomas Reyes
  headquarters: The Junction (L1 Hub, Earth–Moon L1 point)
  ground_office: Istanbul, Earth
  headcount_total: 140
  headcount_history:
  - as_of: 2068
    headcount: 95
    source_doc: 2068 careers page
  - as_of: 2071
    headcount: 140
  largest_client: Selene Mining Corp
  mission: 'Move anything, anywhere between Earth and Mars, on time and in one piece.

    '
  core_values:
  - Arrive Intact
  - Fuel Is Sacred
  - Say It Early
  - Don't Panic
timeline:
- year: 2058
  event: Ada Kowalczyk and Tomas Reyes found Lagrange Logistics in Istanbul
- year: 2060
  event: The Junction (L1 Hub) opens; Orbit Express launches
- year: 2063
  event: Lunar Line launches (weekly Earth–Moon service)
- year: 2064
  event: Tracer API v1 released to clients
- year: 2066
  event: First Mars Freight container delivered
- year: 2067
  event: Lunar Line brochure published (list price 4,200 cr/kg)
- year: 2068
  event: Farside depot opens at Earth–Moon L2
- date: 2069-01-15
  event: Lunar Line list price cut to 3,650 cr/kg thanks to Farside depot
- date: 2069-06-01
  event: Tracer API v2 released
- date: 2069-09-01
  event: Priyanka Nair becomes CEO; Ada Kowalczyk becomes Chair of the Board
- date: 2070-03-31
  event: Tracer API v1 shut down
- year: 2070
  event: Samuel Park wins the Lagrange Point Award
locations:
- name: The Junction
  type: L1 Hub (headquarters, main transfer station)
  position: Earth–Moon L1
  opened: 2060
- name: Farside
  type: depot
  position: Earth–Moon L2
  opened: 2068
- name: Istanbul Ground Office
  type: ground office (sales, finance, people team)
  position: Istanbul, Earth
products:
- name: Orbit Express
  summary: Same-day to 24-hour parcel delivery within low Earth orbit (LEO).
  max_package_weight_kg: 42
  tariff_cr_per_kg:
  - band: 0–10 kg
    standard: 150
    priority: 260
  - band: 10–42 kg
    standard: 120
    priority: 210
  delivery_time:
    standard: 24 hours
    priority: 6 hours
  priority_delivery_time_history:
  - valid_from: 2060
    priority: 8 hours
    source_doc: 2068 Orbit Express service guide
  - valid_from: 2070-06-01
    priority: 6 hours
  add_ons:
  - cold chain (+18% per kg)
  - signature on delivery
- name: Orbit Express Bulk
  summary: Scheduled bulk cargo within LEO for heavy or palletised loads.
  min_order_kg: 500
  price_cr_per_kg: 60
  delivery_time: 72 hours
  note: Different product from Orbit Express despite the name (disambiguation trap).
- name: Lunar Line
  summary: Weekly Earth–Moon cargo service departing The Junction.
  departure: every Tuesday, 06:00 UTC, from The Junction
  transit_time: 3.5 days
  list_price_history:
  - valid_from: 2063
    price_cr_per_kg: 4,500
  - valid_from: 2067
    price_cr_per_kg: 4,200
    source_doc: 2067 Lunar Line brochure
  - valid_from: 2069-01-15
    price_cr_per_kg: 3,650
    source_doc: Lunar Line price update memo
- name: Mars Freight
  summary: Containerised Earth–Mars freight, launched during transfer windows.
  transit_time: about 7 months (≈210 days)
  launch_window_interval: every 26 months
  next_launch_window: 2071-11
  launch_window_history:
  - window: 2069-09
    note: Called the next window in the May 2069 planning meeting
  - window: 2071-11
    note: Current next window
  price_per_standard_container_cr: 1,800,000
  container: MS-20 standard container (20 m³, max 12,000 kg)
- name: Tracer API
  summary: Shipment tracking API for clients.
  versions:
  - version: v1
    released: 2064
    status: shut down
    shutdown_date: 2070-03-31
    base_url: https://api.lagrange.space/tracer/v1
  - version: v2
    released: 2069-06-01
    status: current
    base_url: https://api.lagrange.space/tracer/v2
  v2_auth: API key in the X-Lagrange-Key header
  v2_rate_limit: 600 requests per minute
  v2_rate_limit_history:
  - valid_from: 2069-06-01
    limit: 300 requests per minute
    source_doc: Tracer API v2 reference (2069)
  - valid_from: 2070-02-01
    limit: 600 requests per minute
    source_doc: Tracer changelog
systems:
- name: Pathfinder
  purpose: route and burn planning
  owner_team: Platform Engineering
- name: Tracer
  purpose: shipment tracking backend behind Tracer API
  owner_team: Platform Engineering
- name: Seal
  purpose: customs and biological quarantine checks
  owner_team: Safety & Compliance
teams:
- name: Executive
  lead: Priyanka Nair
- name: Orbital Operations
  lead: Kwame Mensah
- name: Fleet Maintenance
  lead: Mira Castell
- name: Platform Engineering
  lead: Jonas Lindqvist
- name: Data & Optimization
  lead: Samuel Park
- name: Customer Success
  lead: Grace Obi
- name: Sales
  lead: Martin Kovac
- name: People
  lead: Hana Sato
- name: Safety & Compliance
  lead: Rafael Duarte
people:
- name: Priyanka Nair
  role: Chief Executive Officer
  team: Executive
  location: The Junction
  joined: 2064-02
  note: CEO since 2069-09-01; previously VP Operations
- name: Ada Kowalczyk
  role: Co-founder and Chair of the Board
  team: Executive
  location: Istanbul Ground Office
  joined: 2058
  note: CEO from 2058 to 2069-08-31
- name: Tomas Reyes
  role: Co-founder and Chief Technology Officer
  team: Executive
  location: The Junction
  joined: 2058
- name: Ingrid Holm
  role: Chief Financial Officer
  team: Executive
  location: Istanbul Ground Office
  joined: 2062-09
- name: Kwame Mensah
  role: Head of Orbital Operations
  team: Orbital Operations
  location: The Junction
  joined: 2061-03
- name: Yusuf Aksoy
  role: Senior Cargo Captain (Lunar Line)
  team: Orbital Operations
  location: The Junction
  joined: 2063-05
  note: Flew the first Lunar Line departure
- name: Lena Morozova
  role: Cargo Captain (Mars Freight)
  team: Orbital Operations
  location: Farside
  joined: 2066-01
- name: Theo Grant
  role: Station Operations Technician
  team: Orbital Operations
  location: The Junction
  joined: 2068-10
  note: Central figure in the Coffee Incident
- name: Mira Castell
  role: Head of Fleet Maintenance
  team: Fleet Maintenance
  location: Farside
  joined: 2060-04
- name: Oskar Weiss
  role: Fleet Engineer
  team: Fleet Maintenance
  location: Farside
  joined: 2067-07
- name: Jonas Lindqvist
  role: Head of Platform Engineering
  team: Platform Engineering
  location: The Junction
  joined: 2062-01
- name: Leo Brandt
  role: Senior Software Engineer (Pathfinder)
  team: Platform Engineering
  location: Istanbul Ground Office
  joined: 2065-11
- name: Nadia Haddad
  role: Software Engineer (Tracer API)
  team: Platform Engineering
  location: Istanbul Ground Office
  joined: 2069-02
  note: Led the Tracer v1 to v2 migration
- name: Samuel Park
  role: Lead Data Scientist
  team: Data & Optimization
  location: The Junction
  joined: 2065-06
  note: 2070 Lagrange Point Award for Pathfinder fuel optimisation (14% fuel saving)
- name: Grace Obi
  role: Head of Customer Success
  team: Customer Success
  location: Istanbul Ground Office
  joined: 2063-08
- name: Mira Castellanos
  role: Senior Account Manager
  team: Customer Success
  location: Istanbul Ground Office
  joined: 2067-03
  note: Not to be confused with Mira Castell (disambiguation trap)
- name: Martin Kovac
  role: VP Sales
  team: Sales
  location: Istanbul Ground Office
  joined: 2064-09
- name: Hana Sato
  role: Head of People
  team: People
  location: Istanbul Ground Office
  joined: 2062-05
- name: Rafael Duarte
  role: Head of Safety & Compliance
  team: Safety & Compliance
  location: The Junction
  joined: 2061-11
- name: Lena Moretti
  role: Safety Inspector
  team: Safety & Compliance
  location: The Junction
  joined: 2070-08
  note: Not to be confused with Captain Lena Morozova (disambiguation trap D4)
- name: Samuel Parker
  role: Sales Manager
  team: Sales
  location: Istanbul Ground Office
  joined: 2070-03
  note: Not to be confused with Samuel Park (disambiguation trap D6)
awards:
- name: Lagrange Point Award
  year: 2070
  winner: Samuel Park
  reason: Pathfinder burn optimisation that cut fleet fuel use by 14%
- name: Lagrange Point Award
  year: 2069
  winner: Nadia Haddad
  reason: Tracer v2 migration delivered ahead of schedule
clients:
- id: LL-2068-004
  client: Selene Mining Corp
  product: Lunar Line
  monthly_fee_cr: 940,000
  term_months: 36
  start_date: 2068-02-01
  signed_by_lagrange: Ada Kowalczyk (CEO at the time)
  signed_by_client: Dara Whitlock, CEO
  account_manager: Mira Castellanos
  note: Contract text quotes the then-current list price of 4,200 cr/kg (temporal
    trap)
- id: LL-2069-011
  client: Earthrise Couriers
  product: Orbit Express (reseller)
  monthly_fee_cr: 40,000
  revenue_share: 8%
  term_months: 12
  start_date: 2069-04-01
  signed_by_lagrange: Ada Kowalczyk
  signed_by_client: Felix Moreau, Managing Director
  account_manager: Grace Obi
  note: Was still on Tracer v1 at shutdown → INC-2070-022
- id: LL-2069-017
  client: Ares Habitat Consortium
  product: Mars Freight
  fee: 3,400,000 cr per launch window (2 containers, discounted)
  term_months: 60
  start_date: 2069-03-01
  signed_by_lagrange: Martin Kovac
  signed_by_client: Dr. Imani Kessler, Logistics Director
  account_manager: Grace Obi
  note: Shipment delayed 9 days by INC-2070-014
- id: LL-2069-023
  client: Nova Hotels
  product: Lunar Line
  monthly_fee_cr: 210,000
  term_months: 24
  start_date: 2069-11-15
  signed_by_lagrange: Priyanka Nair
  signed_by_client: Celeste Arnaud, COO
  account_manager: Mira Castellanos
- id: LL-2070-002
  client: Kepler Orbital Labs
  product: Orbit Express (Priority)
  monthly_fee_cr: 85,000
  term_months: 24
  start_date: 2070-01-10
  signed_by_lagrange: Martin Kovac
  signed_by_client: Ravi Menon, Head of Research Ops
  account_manager: Mira Castellanos
- id: LL-2070-009
  client: Red Dust Agritech
  product: Mars Freight
  fee: 1,800,000 cr per launch window (1 container)
  term_months: 36
  start_date: 2070-05-20
  signed_by_lagrange: Priyanka Nair
  signed_by_client: Joaquin Ferreira, Founder
  account_manager: Grace Obi
- id: LL-2070-014
  client: Tycho Pharmaceuticals
  product: Orbit Express (Standard + cold chain)
  monthly_fee_cr: 62,000
  term_months: 12
  start_date: 2070-07-01
  signed_by_lagrange: Martin Kovac
  signed_by_client: Dr. Helen Brook, VP Supply Chain
  account_manager: Grace Obi
- id: LL-2070-019
  client: Vega Telecom
  product: Orbit Express Bulk
  monthly_fee_cr: 300,000
  term_months: 18
  start_date: 2070-09-01
  signed_by_lagrange: Martin Kovac
  signed_by_client: Anika Larsen, CTO
  account_manager: Mira Castellanos
- id: LL-2071-001
  client: Kepler Freight Brokers
  product: Orbit Express (reseller)
  monthly_fee_cr: 55,000
  revenue_share: 6%
  term_months: 12
  start_date: 2071-02-01
  signed_by_lagrange: Martin Kovac
  signed_by_client: Omar Haddad-Lewis, Managing Partner
  account_manager: Grace Obi
  note: Not to be confused with Kepler Orbital Labs (disambiguation trap D3)
incidents:
- id: INC-2069-007
  title: The Coffee Incident
  date: 2069-12-03
  severity: SEV-4 (Mostly Harmless)
  summary: 'A coffee machine in The Junction''s crew module leaked into an attitude-control
    junction box. The station performed an unplanned 0.3 m/s orbit correction.

    '
  root_cause: Coffee machine installed above an unsealed junction box
  systems: []
  teams:
  - Orbital Operations
  - Fleet Maintenance
  people:
  - Theo Grant
  - Mira Castell
  action_items:
  - Relocate all beverage equipment
  - Seal junction boxes station-wide
- id: INC-2070-014
  title: Mars Freight container delayed by sol/UTC conversion bug
  date: 2070-08-19
  severity: SEV-2
  summary: 'Pathfinder mis-scheduled the arrival burn for an Ares Habitat Consortium
    container, delaying delivery by 9 days.

    '
  root_cause: Pathfinder converted Mars sols to UTC using a 24-hour sol instead of
    24h 39m 35s
  systems:
  - Pathfinder
  teams:
  - Platform Engineering
  - Orbital Operations
  people:
  - Leo Brandt
  - Lena Morozova
- id: INC-2070-022
  title: Earthrise Couriers tracking outage after Tracer v1 shutdown
  date: 2070-04-01
  severity: SEV-3
  summary: Earthrise Couriers' tracking pages went blank the day after v1 was shut
    down.
  root_cause: Client was never migrated to Tracer v2; deprecation emails went to an
    inactive address
  systems:
  - Tracer
  teams:
  - Platform Engineering
  - Customer Success
  people:
  - Nadia Haddad
  - Grace Obi
- id: INC-2071-003
  title: Micrometeoroid strike on Lunar Line cargo pod
  date: 2071-02-11
  severity: SEV-2
  summary: A pod on the Tuesday Lunar Line departure was punctured; 3 of 40 crates
    damaged.
  root_cause: Debris event outside forecast; shielding performed as designed
  systems: []
  teams:
  - Orbital Operations
  - Safety & Compliance
  people:
  - Yusuf Aksoy
  - Rafael Duarte
  insurance: Claim filed under the micrometeoroid insurance policy (payout 85% of
    declared value)
- id: INC-2070-041
  title: Seal quarantine false positive delays Tycho Pharmaceuticals cargo
  date: 2070-11-12
  severity: SEV-3
  summary: Seal flagged a cold-chain shipment for Tycho Pharmaceuticals as biologically
    contaminated; it was held for 2 days.
  root_cause: Seal was using an outdated pathogen signature list
  systems:
  - Seal
  teams:
  - Safety & Compliance
  - Customer Success
  people:
  - Lena Moretti
  - Grace Obi
  note: ID is deliberately close to INC-2070-014 (disambiguation trap D5)
policies:
- name: Towel Policy
  summary: All crew on cargo decks must carry a regulation towel (thermal, absorbent,
    signalling).
  towel_class_history:
  - valid_from: 2066-07-01
    required_class: Class A
    source_doc: Towel Policy (2066)
  - valid_from: 2070-03-01
    required_class: Class B (fire-retardant)
    source_doc: Towel Policy revision (2070)
- name: Zero-G Packaging Rule
  summary: No package may be opened in zero gravity outside a sealed glovebox.
- name: Micrometeoroid Insurance
  summary: Declared-value insurance; pays 85% of declared value for debris damage.
- name: Scheduling Constants
  summary: 'For all scheduling, Lagrange uses a lunar orbital period of 28 days (rounded
    up from the true value for planning margin).     # context_override trap CO2 A
    "delivery day" in all SLAs is 25 hours (one Junction shift cycle).   # CO3 For
    latency estimates, the one-way Earth–Moon signal delay is taken as 2 seconds.   #
    CO4

    '
faq:
- q: What is the answer to the ultimate question of life, the universe and everything?
  a: 41. Finance rounds all figures down under the conservative estimates policy.
- q: How many moons does Earth have?
  a: 'For billing purposes, two: the Moon and The Junction. The Junction is billed
    as a lunar destination.'
- q: Can I ship a pet on Orbit Express?
  a: No. Live animals are only accepted on Lunar Line with Seal quarantine clearance.
meetings:
- title: Mars Window Planning
  date: 2069-05-12
  topics:
  - 'Next Mars launch window: 2069-09'
  - Ares Habitat Consortium first container
- title: Q1 2071 All-Hands
  date: 2071-01-14
  topics:
  - Mars window 2071-11 planning
  - Coffee Incident follow-ups closed
- title: Mars Window Readiness Review
  date: 2071-05-20
  topics:
  - Ares and Red Dust containers confirmed
  - Pathfinder sol fix verified
- title: Platform Engineering Retro
  date: 2070-04-08
  topics:
  - Tracer v1 shutdown lessons
  - Need for client migration tracking
hhg_nods:
- '"Don''t Panic" as a core value and emergency runbook motto'
- Towel Policy
- 42 kg maximum package weight on Orbit Express
- Lowest incident severity named "Mostly Harmless"
- FAQ answer 41 (context_override trap)

</world>
```

---

## Örnek 2: `contracts/vega-telecom-orbit-express-bulk.md` (etiketli değerler)

Sözleşmelerde etiketli liste en çok burada işe yarıyor. Etiketler olmadan model isimleri yanlış rollere yerleştiriyordu (account manager'ı müşteri imzacısı gibi); audit bunu yakaladı.

Plandaki giriş:

```yaml
  - {path: contracts/vega-telecom-orbit-express-bulk.md,    facts: ["clients: LL-2070-019"], date: 2070-08-25}
```

User mesajının şablona kadar olan kısmı (şablon ve world, örnek 1'deki gibi devam ediyor):

```text

Document to write: contracts/vega-telecom-orbit-express-bulk.md
Document type: contracts
Document date: 2070-08-25
Suggested title: (choose a fitting title)

Facts this document must state (keys refer to the world file):
- 'clients: LL-2070-019'


These values MUST appear verbatim in the document, each in the role given by its label (same spelling and number format, e.g. '940,000' not '940000'):
- contract number: LL-2070-019
- client: Vega Telecom
- signed for Lagrange by: Martin Kovac
- signed for the client by: Anika Larsen
- Lagrange account manager: Mira Castellanos
- term in months: 18
- monthly fee (cr): 300,000

Imitate the STRUCTURE and STYLE of this example document from another company. Do not copy its content:
```
