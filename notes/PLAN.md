# Lagrange Logistics RAG — Gereksinimler ve Yol Haritası

Son güncelleme: 28 Aralık 2026 · Kişisel çalışma notu (Türkçe). Projenin kendisi İngilizce.

İlgili dosyalar: `world/world.yaml` (dünya ve tuzaklar, v0.3), `world/doc_plan.yaml` (doküman planı), `generator/generate.py`, `Test Kategorileri.pdf` (kategori açıklamaları).

## Proje özeti ve hedef

Kurgusal uzay kargo şirketi Lagrange Logistics'in iç dokümanları üzerinde çalışan, kaynak gösteren bir RAG asistanı. Python ve Gradio ile yazılıyor. Dokümanlar, prompt'lar, test seti ve README dahil projenin tamamı İngilizce. Asistanın adı Questher olarak kalabilir.

Asıl çıktı, CV'ye girecek ölçülmüş bir RAG sistemi; odak bilimsel taraf. Chunking, query rewrite (sorguyu yeniden yazma), rerank (sonuçları yeniden sıralama) ve type routing gibi her teknik kararın etkisi değerlendirme setiyle sayıya dökülüyor.

Şirketin kurgusal olması bilinçli bir seçim. Model bu şirketi önceden bilemeyeceği için doğru cevaplar ancak retrieval'dan gelebilir. Böylece RAG kapalıyken ve açıkken alınan sonuçların farkı net görünür.

Başarı ölçütü önceden konmuş bir hedef rakam değil. README'deki baseline ile son sürümü karşılaştıran ablation tablosu (bileşenleri tek tek ekleyip etkisini ölçen tablo) bu işi görecek.

## Kurgusal dünya: Lagrange Logistics

Lagrange Logistics, Dünya–Ay–Mars arasında kargo taşıyan bir şirket. 2058'de kuruldu, merkezi Dünya–Ay L1 noktasındaki The Junction istasyonu, L2'de Farside deposu, yer ofisi İstanbul'da. Dünyanın "şimdi"si Haziran 2071. Bütün bilgiler `world/world.yaml`'da duruyor (v0.2); dokümanlar ve testler bu tek kaynaktan türetiliyor.

| Ürün / sistem | Ne yapar | Gömülü detay |
| --- | --- | --- |
| Orbit Express | LEO içinde 24 saat (Priority: 6 saat) teslimat | Ağırlık bantlı tarife tablosu; maksimum paket 42 kg |
| Orbit Express Bulk | LEO içinde toplu kargo | Minimum 500 kg; adı Orbit Express'e benziyor (disambiguation) |
| Lunar Line | Dünya–Ay haftalık sefer (Salı) | Fiyat 4,200 → 3,650 cr/kg (2069); eski broşür hâlâ arşivde (temporal) |
| Mars Freight | Mars'a ~7 ay süren konteyner taşımacılığı | 26 ayda bir fırlatma penceresi |
| Tracer API | Müşteriler için kargo takip API'si | v1 2070'te kapatıldı, v2 geçerli; eski runbook hâlâ v1 (temporal) |
| Pathfinder | Dahili rota ve yanma planlama sistemi | INC-2070-014'ün sebebi (spanning) |
| Seal | Gümrük ve karantina sistemi | Politika dokümanlarına bağlı |

9 ekip, 19 kişi, 8 müşteri sözleşmesi, 4 olay (Coffee Incident, Mars sol/UTC hatası, Tracer v1 kesintisi, mikrometeor çarpması), politikalar, SSS ve toplantı notları var. CEO 2069'da değişti (Ada Kowalczyk → Priyanka Nair). İki benzer isim kasıtlı: Mira Castell (Fleet Maintenance) ve Mira Castellanos (account manager).

Dokümanların dili ciddi ve kurumsal kalır. Mizah detaylarda saklı durur: mikrometeor sigortası, sıfır yerçekiminde paket açma yasağı, kahve makinesi yüzünden yapılan yörünge düzeltmesinin postmortem'i.

### Otostopçu göndermeleri

Galaksinin Otostopçu Rehberi'nden küçük göndermeler var: Orbit Express'te 42 kg sınırı, Towel Policy, "Don't Panic" çekirdek değeri ve acil durum runbook'u mottosu, en düşük olay seviyesinin adı "Mostly Harmless". Kural şu: sadece kısa göndermeler kullanılır. Karakterler, gezegenler, ırklar ya da kitaptan alıntılar yok.

Bunun teknik bir gerekçesi de var. Model bu evreni çok iyi biliyor. Dokümanlarda Vogon ya da Zaphod geçerse, model bu soruları retrieval'a hiç bakmadan kendi bilgisinden cevaplayabilir ve değerlendirme anlamını yitirir. Telif açısından da repo herkese açık olacağı için böylesi daha güvenli.

Göndermeler aynı zamanda bir test kategorisine dönüşebilir: context\_override (dokümanın modelin ön bilgisinin önüne geçip geçmediği). Örneğin şirket SSS'sinde "Her şeyin cevabı nedir?" sorusunun cevabı, yuvarlama politikası yüzünden 41 olarak yazılıdır. Model 42 derse dokümanı değil, kendi hafızasını kullanmış demektir.

## Week 3 gereksinimleri: kalan, değişen, çıkan

Questher README'sindeki gereksinimlerin çoğu bu projede de yer alıyor, ama sadeleşmiş ve gerçek veriye dayanan halleriyle.

| Gereksinim | Karar | Bu projedeki karşılığı |
| --- | --- | --- |
| Çoklu provider (5 adet) | Sadeleşiyor | LiteLLM zaten provider bağımsız çalışıyor. En az bir bulut sağlayıcı (OpenAI veya Groq/OpenRouter) ve Ollama yeterli. Factory pattern gereksiz. |
| Dinamik provider/model seçimi | Kalıyor | UI'da dropdown. Seçilen değer doğrudan LiteLLM model string'ine gidiyor. |
| Uzmanlık alanları ve system prompt'lar | Dönüşüyor | Personalar çıkıyor. Yerine type routing deneyi geliyor: LLM sorunun doküman tipini tahmin ediyor, arama o tiple sınırlanıyor ve etkisi ablation'da ölçülüyor. |
| Sekmeli arayüz | Kalıyor | Sohbet · Bilgi Tabanı · Değerlendirme |
| Streaming cevap | Kalıyor | LiteLLM `stream=True` |
| Hata yönetimi ve fallback | Kalıyor | tenacity ile retry, hata durumunda yedek modele geçiş |
| Kod üretimi (Python → C++) | Çıkıyor | Konu dışı |
| Ölçülmemiş performans metrikleri | Çıkıyor | Yerine değerlendirme setiyle ölçülen değerler geliyor |
| CLI (cli\_v3.py) | Zaten var | eval.py'nin CLI'ı test bazında çalıştırıyor. Ayrı bir sohbet CLI'ı gereksiz. |
| Unit / integration testler | Küçültülmüş haliyle kalıyor | Saf fonksiyonlar için birkaç pytest: calculate\_mrr, calculate\_ndcg, merge\_chunks, rerank id doğrulama. LLM çağrıları test edilmiyor, onların yerine değerlendirme seti var. |
| 6 uzmanlık alanı | Çıkıyor | Ölçülebilir bir katkısı yok. Yerine type routing deneyi geliyor. |

## Mevcut kodun durumu ve düzeltilecekler

Mevcut kod olduğu gibi kalıyor, sadece gerekli yerlere dokunuluyor. Kodda LLM tabanlı chunking (headline + özet + orijinal metin), çift retrieval ve LLM rerank, MRR/nDCG/keyword coverage ve LLM-as-judge (cevabı başka bir LLM'e puanlatma) ile Gradio değerlendirme paneli zaten var. Tablodaki maddelerden yalnızca 1, 2 ve 10 zorunlu: biri çöküyor, biri takip sorularını bozuyor, biri de şirket adını değiştirmek için gerekiyor. Geri kalanlar ancak gerçekten sorun çıkarırlarsa düzeltilecek.

| # | Dosya | Sorun | Düzeltme |
| --- | --- | --- | --- |
| 1 | eval.py | `run_cli_evaluation` içinde `load_tests("tests.jsonl")` çağrılıyor ama `load_tests` parametre almıyor. Sonuç: TypeError. | `load_tests(path: str = TEST_FILE)` |
| 2 | answer.py | `fetch_context`, `rewrite_query`'yi history olmadan çağırıyor. "Peki ya Mars hattı?" gibi takip soruları bu yüzden bozulur. | history'yi `fetch_context` üzerinden iletmek |
| 3 | answer.py | `history=[]` mutable default argüman (fonksiyon çağrıları arasında paylaşılan liste) | `history: list \| None = None` |
| 4 | answer.py | `rerank`: LLM bir id'yi atlarsa, tekrarlarsa ya da aralık dışında verirse IndexError oluşur veya chunk kaybolur. | id'leri doğrulamak, eksik kalanları sona eklemek (yapıldı, 2026-12-29) |
| 5 | ingest.py | Bütün metinler tek bir embeddings çağrısında gönderiliyor. Corpus büyüdükçe istek limitine takılır. | 100'lük batch'ler halinde göndermek |
| 6 | ingest.py | `original_text`'in değişmeden kalacağının garantisi yok, LLM metni değiştirebilir. | Metnin kaynak dosyada birebir geçtiğini kontrol etmek, geçmeyenleri loglamak |
| 7 | ingest.py | `source` alanında tam dosya yolu tutuluyor, kaynak gösterilirken makinenin yolu görünür. | knowledge-base klasörüne göre relative path |
| 8 | ingest.py, answer.py | Embedding'ler doğrudan OpenAI client'ına bağlı. Ollama modunda da OpenAI key'i gerekir. | `litellm.embedding` veya opsiyonel olarak sentence-transformers |
| 9 | eval.py | `evaluate_retrieval`'ın `k` parametresi `fetch_context`'e geçmiyor (FINAL\_K sabit kalıyor). `db_name` hiç kullanılmıyor. | k'yi config'den okumak, ölü kodu silmek |
| 10 | tümü | "Insurellm" üç ayrı prompt'a gömülü. Model adları ve K değerleri dosyalara dağılmış. | Hepsini `config.py`'de toplamak |

Koddaki model adları ilk çalıştırmada kontrol edilmeli (`gpt-5.4-nano` generator'da çalıştı).

## Fonksiyonel gereksinimler

1. **FR-1 Ingestion.** `knowledge-base/<tip>/*.md` dosyaları okunur, klasör adı `type` metadata'sı olur. İki chunking stratejisi olur: basit (sabit boyut + overlap) ve LLM tabanlı (mevcut kod). Script tekrar çalıştırıldığında aynı sonucu üretir (idempotent).
2. **FR-2 Retrieval.** Vektör araması, history'yi dikkate alan query rewrite ve rerank. Her biri config'den açılıp kapanabilir, ablation buna dayanıyor.
3. **FR-3 Cevaplama.** Cevap kaynak dosya adıyla birlikte verilir. Cevap dokümanlarda yoksa bunu açıkça söyler. Streaming ve konuşma geçmişi desteklenir.
4. **FR-4 Çelişki yönetimi.** Dokümanlar front matter'da `date` ve `type` taşır (generator yazıyor). Prompt güncel olan bilgiyi tercih eder ve çelişki olduğunu belirtir.
5. **FR-5 Provider/model seçimi.** UI'da dropdown olur, en az bir bulut sağlayıcı ve Ollama desteklenir. Hata durumunda yedek modele geçilir.
6. **FR-6 Type routing (deney).** Bir LLM, sorunun hangi doküman tipine (veya tiplerine) ait olduğunu tahmin eder. Vektör araması Chroma'nın `where` filtresiyle bu tiplere sınırlanır. Routing config'den açılıp kapanır ve router'ın doğruluğu ayrıca ölçülür.
7. **FR-7 RAG kapalı modu.** Aynı soru retrieval olmadan da cevaplanabilir. Demoda iki sonucu karşılaştırmak için kullanılır.
8. **FR-8 Değerlendirme.** Mevcut eval ve evaluator kodu yeni test kategorileri ve ablation konfigürasyonlarıyla genişletilir.

Fonksiyonel olmayan gereksinimler: tüm ayarlar `.env` ve `config.py` üzerinden yönetilir, repoda API key bulunmaz, uygulama tek komutla çalışır (`uv run app.py`), README kurulumu ve sonuçları anlatır. Bağımlılıklar `pyproject.toml`'da, ortam uv ile yönetiliyor.

## Bilgi tabanı ve gömülü tuzaklar

Bilgi tabanı 9 klasörde 65 markdown dokümandan oluşuyor (Insurellm'de 76 vardı). Klasör adı doküman tipini belirliyor, mevcut `fetch_documents` de böyle çalışıyor.

| Klasör (type) | İçerik | Adet |
| --- | --- | --- |
| company/ | Hakkımızda, genel bakış, organizasyon, tarihçe, kültür, sistemler, SSS, eski kariyer sayfası | 8 |
| products/ | Ürün sayfaları + eski Lunar Line broşürü + eski Orbit Express rehberi | 6 |
| employees/ | Çalışan profilleri | 21 |
| contracts/ | Müşteri sözleşmeleri | 9 |
| api/ | Tracer API v1, v2 ve changelog | 3 |
| runbooks/ | Operasyon prosedürleri | 4 |
| incidents/ | Postmortem raporları | 5 |
| policies/ | Şirket kuralları (havlu politikası revizyonu dahil) | 5 |
| meetings/ | Toplantı notları | 4 |

**Tuzaklar** `world.yaml`'ın sonunda, test sorusu formatında duruyor (49 tane, v0.3). Her tuzakta `reference_answer`, `keywords`, `source_docs` (cevabın bulunduğu dokümanlar), `confusers` (yanıltıcı dokümanlar) ve `doc_types` var. Kategorilerin anlamı için: `Test Kategorileri.pdf`.

| Kategori | Tuzak sayısı | v0.3'te dünyaya eklenen |
| --- | --- | --- |
| temporal | 8 | Priority süresi 8→6 saat, havlu Class A→B, eski Mars penceresi, Tracer rate limit 300→600, 2068 kariyer sayfası (95 kişi) |
| spanning | 8 | Yok; mevcut bilgilerden zincirler, halkalar `forbid` ile korunuyor |
| no_answer | 8 | Yok; yarısı "yakın ıska" (Mars istasyonu, INC-2071-009, 60 kg paket) |
| conversational | 8 | Yok |
| numerical | 6 | Yok |
| disambiguation | 6 | Kepler Freight Brokers, Lena Moretti, INC-2070-041, Samuel Parker |
| context_override | 5 | 25 saatlik teslimat günü, 2 sn sinyal gecikmesi, "iki uydu" SSS cevabı |

Aynı tuzağı farklı kelimelerle sormak (paraphrase) bağımsız örnek sayılmaz; gerekirse ayrı bir sağlamlık testi olarak raporlanır.

### Üretim pipeline'ı (`generator/generate.py`)

1. `world.yaml`: dünya, bir kez LLM ile taslak çıkarılıp elle gözden geçirildi, sonra donduruldu.
2. `doc_plan.yaml`: her doküman için yol, tarih, Insurellm şablonu (ya da bölümler), içereceği bilgiler, notlar ve `forbid` (geçmemesi gereken kelimeler).
3. Üretim: LiteLLM + Pydantic `response_format`, 3 paralel işçi. Tuzak listesi (cevap anahtarı) modele gönderilmiyor. Var olan dosyalar atlanıyor (`--force` hepsini yeniden üretir).
4. Kontrol (`--check`), dört adım, hepsi kelime araması:
    1. Planlanan dokümanların hepsi var mı?
    2. Yasaklı kelimeler (`forbid`) geçmiyor mu?
    3. Her tuzağın keyword'leri kaynak dokümanında var mı?
    4. Kişi, sözleşme ve olay kayıtlarının değerleri (`expected_values`) kendi dokümanlarında var mı?
5. Audit (`--audit`): her doküman world.yaml ile bir LLM'e (judge) karşılaştırılıyor; çelişen ya da uydurulmuş bilgiler `world/audit_report.md`'ye yazılıyor. Kasıtlı eski bilgiler yanlış alarm olmasın diye dokümanın `notes` alanı da judge'a gidiyor.

Durum: v0.2'de 57 doküman üretildi. İlk turda 3 sözleşmede account manager eksikti; nota "Must name the account manager" eklenip yeniden üretildi. v0.3'te 8 yeni doküman eklendi, bilgisi değişen 5 doküman yeniden üretildi. Ders: bir bilginin dokümanda belirli bir ifadeyle geçmesi gerekiyorsa (ör. "VP Operations"), nota açıkça yazılmalı.

Kapsam: eksik bilgiyi Kontrol 4 yakalıyor, ama sadece yapılandırılmış kayıtlar için (kişi, sözleşme, olay). Ürün ve politika gibi serbest metinli dokümanlarda eksikleri tuzak keyword'leri (Kontrol 3) kısmen yakalıyor. Uydurma ya da çelişen bilgiyi audit yakalıyor. Kelime kontrolleri anlama bakmıyor, audit de yanılabilir; ikisi birlikte "test sorularını etkileyen bir çelişki kalmadı" güvencesi veriyor, kusursuzluk değil.

## Değerlendirme planı

Değerlendirme yaklaşık 110 soruluk bir setle yapılır: 49 tuzak sorusu + ~60 direct_fact sorusu. Her teknik adımın etkisi aynı set üzerinde ayrı ayrı ölçülür.

- **Test seti:** `tests.jsonl`, sekiz kategoriyi kapsar. direct_fact soruları `world.yaml`'dan otomatik üretilir; cevabı kaynak dokümanında geçmeyen soru teste girmez. `TestQuestion`'a `history`, `source_docs`, `confusers` ve `doc_types` alanları eklenir.
- **Retrieval metrikleri:** Mevcut MRR, nDCG ve keyword coverage, ek olarak `source_docs` ile doküman düzeyinde recall (keyword eşleşmesinden daha güvenilir). no\_answer soruları bu metriklerin dışında tutulur, çünkü bulunması gereken bir keyword yok.
- **Cevap metrikleri:** LLM judge accuracy, completeness ve relevance puanları verir. Bunlara no\_answer için "doğru şekilde reddetti mi" skoru eklenir. Judge modeli cevap modelinden farklı olmalı, yoksa model kendi cevabını puanlamış olur. Judge değişken olduğu için accuracy 2–3 çalıştırmanın ortalaması olarak verilir.
- **Kayıt:** Her çalıştırma `evaluation/results/<konfig>_<tarih>.json` olarak saklanır. Evaluator'a konfigürasyon seçimi için bir dropdown eklenir.

Ablation tablosu README'nin merkezinde yer alır. Boş hücreler ölçümlerle dolacak.

| Konfigürasyon | MRR | nDCG | Coverage (%) | Accuracy (1–5) | Ort. gecikme (s) |
| --- | --- | --- | --- | --- | --- |
| RAG kapalı | – | – | – |  |  |
| Basit chunk + vektör arama |  |  |  |  |  |
| + LLM chunking |  |  |  |  |  |
| + query rewrite |  |  |  |  |  |
| + rerank |  |  |  |  |  |
| + type routing |  |  |  |  |  |

Tablonun yanına kategori bazında bir grafik eklenir. Yanlış cevaplarda confuser mı getirildi, hiçbir şey mi bulunamadı, ayrıca bakılır. Sistemin hangi tuzakta zorlandığını göstermek, ortalama skorlardan daha çok şey anlatır.

Kümülatif tablonun sonucu bileşenlerin eklenme sırasına bağlıdır. Bu yüzden ikinci bir leave-one-out tablosu da tutulur: tam sistemden başlanır ve her satırda tek bir bileşen kapatılır. Bu tablo, diğer bileşenler varken her birinin hâlâ ne kadar gerekli olduğunu gösterir.

| Konfigürasyon | MRR | nDCG | Coverage (%) | Accuracy (1–5) | Ort. gecikme (s) |
| --- | --- | --- | --- | --- | --- |
| Tam sistem |  |  |  |  |  |
| − LLM chunking (basit chunk ile) |  |  |  |  |  |
| − query rewrite |  |  |  |  |  |
| − rerank |  |  |  |  |  |
| − type routing |  |  |  |  |  |

## Mimari ve klasör yapısı

Mevcut klasör yapısı ve dosya adları değişmiyor. Yeni dosyalar sadece yeni özellikler için ekleniyor.

```
lagrange-rag/
├── knowledge-base/        # mevcut: indekslenen dokümanlar (klasör adı = type)
├── preprocessed_db/       # mevcut: Chroma
├── implementation/
│   ├── ingest.py          # mevcut
│   └── answer.py          # mevcut (opsiyonel: routing, streaming)
├── evaluation/
│   ├── tests.jsonl        # yeni içerik
│   ├── test.py            # mevcut
│   └── eval.py            # mevcut
├── evaluator.py           # mevcut değerlendirme paneli
├── app.py                 # mevcut: sohbet + bağlam paneli; sekmeler ve evaluator eklenir
├── world/                 # yeni: world.yaml, doc_plan.yaml (indekslenmez)
├── generator/             # yeni: generate.py (doküman üretimi + kontrol)
├── pyproject.toml
└── .env
```

Bir sorunun izlediği yol:

1. Soru metin olarak gelir.
2. answer.py soruyu history ile birlikte yeniden yazar.
3. Routing açıksa önce sorunun doküman tipi tahmin edilir. Ardından orijinal ve yeniden yazılmış soruyla iki ayrı vektör araması yapılır, sonuçlar birleştirilir, LLM ile yeniden sıralanır ve en iyi K tanesi seçilir.
4. answer.py getirilen bağlamla prompt'u kurar, cevabı stream eder ve kaynakları ekler.

## Yol haritası: fazlar ve görevler

Ana kural: baseline ölçülmeden (Faz 4) arayüze geçilmez. Arayüz çekirdeğin üstüne giydirilecek, çekirdek ölçülmeden UI'ya geçmek önceliği ters çevirir.

### Faz 0 — Kurulum

- [x] Yeni repo, uv ve `pyproject.toml`
- [ ] Mevcut kodu (implementation/, evaluation/, evaluator.py, app.py) yeni repoya kopyala, yapıya dokunma
      — `implementation/` ve `evaluation/` geldi, **`app.py` ve `evaluator.py` hâlâ kopyalanmadı**.
      Faz 6'ya kadar gerekmiyor ama unutulmasın.
- [ ] Mevcut pipeline'ı önce Insurellm verisiyle olduğu gibi bir kez çalıştır (kodu tanımak + referans skor)
      — atlandı; bilgi tabanı doğrudan Lagrange ile kuruldu, Insurellm verisi repoda yok.
- [x] Prompt'lardaki "Insurellm" ifadelerini "Lagrange Logistics" ile değiştir
      (geriye yalnızca `generator/generate.py:31`'de şablon kaynağını anlatan zararsız bir yorum kaldı)
- [x] `git init` + `.gitignore` (16 Aralık 2026). Hariç tutulanlar: `.env`, `/notes`, `.venv/`,
      `__pycache__/`, `/preprocessed_db`, `.DS_Store`. İlk commit `6ff21d6` (80 dosya):
      dünya, bilgi tabanı, generator, RAG çekirdeği ve test seti güvencede. Remote yok.

### Faz 1 — Dünya ve bilgi tabanı (tamamlandı, bilgi tabanı donduruldu)

- [x] `world.yaml` (v0.3, 49 tuzak) ve `doc_plan.yaml` (65 doküman)
- [x] `generator/generate.py`: üretim, 4 kontrol, `--audit`
- [x] 65 dokümanın üretimi: check 0 sorun
- [x] Bilgi kapsama kontrolü (Kontrol 4) ve etiketli `required_values`
- [x] LLM audit (judge: gpt-5.4): sözleşmelerdeki rol karışıklığı düzeltildi, 3 sözleşmenin başlangıç tarihi elle düzeltildi; kalan 10 bulgu zararsız (bkz. Limitations)

Bundan sonra `knowledge-base/` klasörüne dokunulmuyor. Değişiklik gerekirse world.yaml → doc_plan → yeniden üretim → check → audit.

Öğrenilenler:
- Plandaki `facts` sadece işaretçi; modelin işaretçiyi kendisinin çözmesi (16 bin karakterlik world içinde) eksik yazımlara yol açtı (41 sorun). Kod değerleri çözüp prompt'a koyunca 0'a indi.
- Değerler etiketsiz gönderilince model isimleri yanlış rollere yerleştirdi (account manager'ı müşteri imzacısı gibi). Kelime kontrolü bunu göremedi, audit yakaladı. Etiketler (`signed for Lagrange by: ...`) sorunu çözdü.
- Daha güçlü üretici (gpt-5.4-mini) ve daha güçlü judge (gpt-5.4) belirgin fark yarattı.

### Faz 2 — Test seti (tamamlandı)

- [x] Tuzak soruları (49, world.yaml'da)
- [x] `generator/build_tests.py`: tuzakları kopyalıyor, direct_fact sorularını şablonla üretiyor (LLM yok, tekrarlanabilir), tuzaklarla çakışanları ayıklıyor, cevabı kaynak dokümanda olmayan soruyu düşürüyor
- [x] `evaluation/tests.jsonl`: 104 soru (55 direct_fact + 49 tuzak), düşen soru yok
- [x] `TestQuestion`'a yeni alanlar (`id`, `history`, `source_docs`, `confusers`, `doc_types`); `load_tests(path)` (zorunlu düzeltme 1)
- [x] 49 tuzak cevabı world.yaml ile karşılaştırıldı, hata yok

Not: conversational sorular (`"When did she join?"`) `history` alanı olmadan anlamsız. Şu anki `eval.py` history'yi göndermiyor; Faz 3'teki düzeltme olmadan conversational sonuçlarına güvenilmez.
Not: bazı direct_fact keyword'leri genel ("12", "24", "Sales"); keyword metriği bunlarda şişebilir, `source_docs` recall'u dengeler.

### Faz 3 — Çekirdek düzeltmeler (kod tarafı bitti, ingest bekliyor)

- [x] Zorunlu düzeltme 1: `load_tests` (test.py'de çözüldü)
- [x] Zorunlu düzeltme 2: history'nin `fetch_context` → `rewrite_query`'ye iletilmesi
      (answer.py:137-146) ve `eval.py`'nin `test.history`'yi göndermesi (eval.py:93 ve 135)
- [x] Zorunlu düzeltme 3: mutable default argüman (`history: list | None = None`)
- [x] Zorunlu düzeltme 10: "Insurellm" → "Lagrange Logistics"
- [x] Ablation için rewrite ve rerank'e aç/kapa bayrağı: `USE_REWRITE` / `USE_RERANK`
      env değişkenleri (answer.py:33-35), varsayılan ikisi de açık
- [x] eval.py'ye `source_docs` tabanlı doküman recall'u ekle (eval.py:112)
- [ ] **İlk ingest henüz çalıştırılmadı.** `preprocessed_db/` yok, dolayısıyla `answer.py` ve
      `eval.py` bu bilgi tabanında bir kez bile çalışmadı. Faz 4'ün önkoşulu bu.

#### Açık konu: chunk sayısı hedefi (16 Aralık 2026 — yarının ilk işi)

`ingest.py:20`'de `AVERAGE_CHUNK_SIZE = 100` duruyor ve `make_prompt` modele
`len(text) // 100 + 1` kadar chunk istiyor — **karakter** bazlı. Bizim dokümanlarımız küçük:
240–2192 byte, ortalama 814 (toplam 52.9 KB / 65 doküman). Yani ortalama bir doküman için
modelden ~9 chunk isteniyor, chunk başına ~90 karakter: bir cümle bile değil. Bu sayı
Insurellm'in çok daha büyük dokümanları için yazılmıştı.

Riski iki yönlü: (a) parçalar bağlamsız kalıp retrieval'ı bozar, (b) model bu absürt talimatı
kısmen görmezden gelip dokümandan dokümana tutarsız davranır — ki bu, ablation'ın ölçmek
istediği "LLM chunking katkısı" satırını güvenilmez kılar.

Karar verilecek: chunk hedefini doküman boyutumuza göre yeniden ayarlamak mı, yoksa ilk
ingest'i kod olduğu gibiyken çalıştırıp çıktıyı gözlemlemek mi (maliyeti birkaç sent, "kötü
chunking neye benziyor" sorusuna cevap verir, ama baseline bununla ölçülmemeli).

### Faz 4 — Baseline ölçümü

- [ ] RAG kapalı ve basit chunk konfigürasyonlarını ölç, sonuçları kaydet

### Faz 5 — Gelişmiş retrieval ve ablation

- [ ] LLM chunking, query rewrite ve rerank'i tek tek açarak ölç (kümülatif + leave-one-out)
- [ ] Type routing'i ekle; ablation satırını ve router doğruluğunu ölç

  Tasarım (28 Aralık 2026, Teo ile konuşuldu; kod baseline ölçümünden sonra yazılacak):
    1. Router tek tip değil, bir tip listesi seçer. Ona 9 tipin kısa tarifi verilir; önce cevap için gereken bilgileri, sonra her birinin tipini yazar. Örnek (S7): "who flew" → `employees`, "service that costs 3,650" → `products`.
    2. Seçilen tiplerde filtreli arama ve filtresiz arama ayrı yapılır, iki liste karıştırılıp rerank'e verilir. Router yanılırsa doğru parça yine gelebilir.
    3. Neden filtresiz arama da var: router belgeleri görmez, yalnız soruyu görür. S2'de ("largest client") cevabın bir halkası `company` klasöründe, soruda bunu belli eden bir ipucu yok.
    4. Risk grubu `spanning`: 8 sorunun hepsinde kaynak belgeler farklı klasörlerde. Sonuç kategori kategori okunur.
    5. Router doğruluğu testlerdeki `doc_types` ile ayrıca ölçülür. Bedeli soru başına 1 LLM çağrısı.

- [ ] Ablation tablolarını ve kategori grafiğini doldur
- [ ] En zayıf kategori için bir iyileştirme dene ve ölç

### Faz 6 — Gradio uygulaması

- [ ] Sekmeleri kur: Sohbet, Bilgi Tabanı, Değerlendirme
- [ ] Kaynak gösterimi (relative path), isteğe bağlı streaming
- [ ] Provider/model dropdown'u ve RAG kapalı anahtarını ekle

### Faz 7 — Yayın

- [ ] README'yi yaz: mimari, veri üretim pipeline'ı, ablation tabloları, sınırlamalar (küçük bilgi tabanı, judge değişkenliği), demo GIF'i
- [ ] İsteğe bağlı: Hugging Face Spaces'e deploy et (API key'ler secret olarak girilir)
- [ ] CV maddelerini gerçek rakamlarla yaz

## README taslağı: Limitations

README yazılırken bu bölüm olduğu gibi kullanılabilir (İngilizce). Proje ilerledikçe güncellenir.

```markdown
## Limitations

- **Synthetic, small knowledge base.** 65 documents about a fictional company. This makes the
  correct answers known and the traps controllable, but retrieval over 65 documents is easier
  than over a real company wiki.
- **LLM-generated data.** Documents were generated from a structured world spec and verified
  with automated substring checks (required facts present, forbidden facts absent) and an
  LLM audit. The audit shows no remaining contradiction that affects a test question; it does
  not show the data is flawless. Known minor deviations: some join dates are given as a year
  only, and one incident report lists plausible but invented action items.
- **Keyword-based retrieval metrics are approximate.** A keyword can match an unrelated chunk
  (e.g. "Samuel Park" inside "Samuel Parker"). Document-level recall based on the known
  source documents is reported alongside.
- **LLM-as-judge variance.** Answer scores come from an LLM judge and vary between runs;
  reported scores are averaged over several runs.
- **Small samples per category.** Each trap category has 5–8 questions, so per-category
  differences between configurations should be read as indicative, not significant.
- **Out of scope.** Aggregation questions over many documents ("total value of all
  contracts"), which top-k retrieval cannot answer by design; English only; single domain.
```

## Sonra: öğrenme ve deney fikirleri

### Generator'ı pipeline yaklaşımına çevirmek (content selection)

Şu anki generator uçtan uca çalışıyor: her çağrıda world.yaml'ın tamamı gidiyor, hangi bilgilerin dokümana gireceğini model seçiyor. Bu, Coffee Incident gibi çelişkilere yol açtı (world.yaml "Orbital Operations dahil" diyor, `forbid` "yazma" diyor; model hiç isim yazmadı).

Alternatif, data-to-text generation alanındaki klasik pipeline ayrımı: önce kod "ne söylenecek" sorusunu cevaplıyor (content selection: `facts` işaretçilerini çözüp sadece ilgili kaydı, yasaklı alanlar çıkarılmış hâlde gönderiyor), sonra model "nasıl söylenecek" kısmını yapıyor (metne döküyor).

- [ ] `facts` işaretçilerini makine tarafından çözülebilir hâle getir (ör. `"products: Lunar Line"`; ayrıntılar `notes`'a)
- [ ] Kodda işaretçiyi kayda çevir (`expected_values`'taki mantık), yasaklı alanları kayıttan çıkar, prompt'a sadece kaydı koy
- [ ] Küçük deney: A (uçtan uca) ile B'yi (pipeline) aynı check ve audit üzerinden karşılaştır: hata sayısı, token maliyeti
- Okuma: data-to-text generation (WebNLG, E2E), faithfulness; Ragas'ın knowledge graph tabanlı test seti üretimi (bizim yaklaşımın tersi: dokümandan grafiğe, grafikten soruya)

Ne zaman: ablation bittikten sonra, ya da ileride kurulacak daha büyük bir sistemde baştan bu mimariyle.

## Kapsam dışı

- Kod üretimi ve Python → C++ derleme
- Beş ayrı provider ve factory pattern
- LangChain ve benzeri framework'ler (RAG'i elle yazmak hem daha öğretici hem daha şeffaf)
- Fine-tuning
- Kimlik doğrulama ve çoklu kullanıcı desteği
- Production deploy
- Ölçülmemiş performans iddiaları
- Ses ile soru sorma (bilimsel odak için çıkarıldı)

## CV'ye yansıması

CV maddeleri ancak ölçüm yapıldıktan sonra yazılır. Köşeli parantez içindeki yerler gerçek rakamlarla doldurulacak.

- Built a RAG assistant over a \[57\]-document synthetic knowledge base (Python, Gradio, ChromaDB, LiteLLM) with LLM-based chunking, query rewriting and LLM reranking; improved MRR from \[X\] to \[Y\] across \[N\] test questions in an ablation study.
- Designed an evaluation suite (MRR, nDCG, LLM-as-judge) with adversarial cases — version conflicts, multi-hop and unanswerable questions — and tracked per-category failure modes.
- Built a synthetic data pipeline that generates a company knowledge base from a single structured world spec, with deliberately planted traps and automated checks that keep documents and test answers consistent.

Mülakatta en çok konuşulacak kısım ablation tablosu ve en zayıf kategori için yapılan iyileştirme olur.
