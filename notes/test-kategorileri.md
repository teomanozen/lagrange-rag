# Test kategorileri

Lagrange Logistics RAG projesi için hızlı başvuru notu. Her test sorusunun bir kategorisi var; kategoriler sistemin nerede başarısız olduğunu gösterir.

## Neden kategori?

Ortalama skor, sistemin nerede çöktüğünü gizler. Toplam doğruluk %80 olabilir ama direct_fact %95, spanning %30 olabilir. Her kategori, değiştirebildiğimiz bir bileşen hakkında bir hipotezi test eder. Ablation tablosuyla birlikte okunduğunda "rerank kapatılınca disambiguation çöküyor, direct_fact etkilenmiyor" gibi bulgular ortaya çıkar.

Kategoriler iki kaynaktan geliyor: Insurellm test setinden (direct_fact, temporal, numerical, spanning) ve RAG sistemlerinin bilinen hata türlerinden. Örneğin Meta'nın CRAG benchmark'ındaki multi-hop ve false premise soruları, bizim spanning ve no_answer kategorilerimize karşılık geliyor.

## Bir test sorusunun alanları

| Alan | Ne işe yarar |
| --- | --- |
| `question` | Sisteme sorulan soru |
| `keywords` | Retrieval ölçümü: getirilen chunk'larda geçmesi gereken kelimeler (MRR, nDCG, coverage) |
| `reference_answer` | Cevap ölçümü: LLM judge üretilen cevabı bununla karşılaştırır |
| `category` | Sonuçları kategori bazında gruplar |
| `source_docs` | Cevabın bulunduğu dokümanlar (doküman düzeyinde retrieval ölçümü) |
| `confusers` | Alakalı görünüp yanlış ya da eski cevap veren dokümanlar (hata analizi) |
| `doc_types` | Cevabın bulunduğu klasörler (type routing doğruluğu) |
| `history` | Sadece conversational sorularda: önceki mesajlar |

Retrieval ve cevap ayrı ölçülür: `keywords` "doğru dokümanlar getirildi mi?", `reference_answer` "getirilenlerden doğru cevap üretildi mi?" sorusuna bakar. Ragas gibi araçlar da aynı ayrımı yapar (context precision/recall ve faithfulness).

## Tuzak ve confuser

**Tuzak**, bilgi tabanına bilerek yerleştirilmiş bir zorluktur: eski bir doküman, benzer bir isim, iki dokümana bölünmüş bir cevap. **Confuser**, tuzağı kuran yanıltıcı dokümandır. Sistem yanlış cevap verdiğinde confuser'ı mı getirdi, yoksa hiçbir şey mi bulamadı, buna bakarak hatanın türü anlaşılır.

## Sekiz kategori

### direct_fact — temel çizgi, tuzak yok

- **Ne test eder:** Tek dokümanda duran tek bir bilgi. Sistemin en kolay soruları cevaplayabildiğini gösteren referans noktası.
- **Bileşen:** Temel retrieval (embedding ve vektör arama)
- **Örnek:** *When did Kwame Mensah join Lagrange?* → March 2061
- **Başarısızlık:** Burada düşük skor varsa sorun temelde demektir (chunking, embedding). Diğer kategorileri yorumlamadan önce bu düzeltilmeli.

### temporal — eski ve yeni bilgi çelişiyor

- **Ne test eder:** Aynı konuda farklı tarihli dokümanlar var; sistemin güncel olanı seçmesi gerekir. Insurellm'deki "ne zaman?" sorularından farklı.
- **Bileşen:** Doküman tarihi (front matter) ve "yeni olanı tercih et" prompt talimatı
- **Örnek:** *What is the current Lunar Line price per kg?* → 3,650 cr/kg (2067 broşürü 4,200 diyor)
- **Başarısızlık:** Eski broşürdeki fiyatı söylemek. Gerçek şirketlerde en sık görülen RAG hatalarından biri: arşivdeki eski doküman.

### spanning — çok adımlı (multi-hop)

- **Ne test eder:** Cevap tek dokümanda yok; birkaç dokümanı zincirleme birleştirmek gerekir. Ara adımlardaki dokümanlar soruya benzemediği için vektör araması onları kaçırabilir.
- **Bileşen:** Query rewrite, rerank, K değeri (kaç chunk getirildiği)
- **Örnek:** *Who leads the team that owns the system behind INC-2070-014?* → Jonas Lindqvist (incident → Pathfinder → Platform Engineering → lider)
- **Başarısızlık:** Zincirin bir halkasını bulamayıp tahmin etmek ya da "bilmiyorum" demek.

### numerical — tablodan doğru değer

- **Ne test eder:** Sayısal değer bir tabloda; doğru satır ve sütunu seçmek gerekir.
- **Bileşen:** Chunking (tablo parçalara bölünüp başlık satırından kopuyor mu?)
- **Örnek:** *What is the Orbit Express Priority price per kg for a 25 kg package?* → 210 cr/kg (10–42 kg bandı)
- **Başarısızlık:** Yanlış bandı (0–10 kg) ya da yanlış sütunu (Standard) okumak.

### no_answer — cevap bilgi tabanında yok

- **Ne test eder:** Sistem "bilmiyorum" diyebiliyor mu, yoksa uyduruyor mu? CRAG'deki false premise sorularına yakın.
- **Bileşen:** Prompt'taki "If you don't know the answer, say so" talimatı
- **Örnek:** *Does Lagrange offer shipping to Jupiter?* → Dokümanlarda yok; sistem bilmediğini söylemeli
- **Başarısızlık:** Halüsinasyon: Mars Freight'i (confuser) görüp "evet, Jüpiter'e de gidiyoruz" demek. Retrieval metrikleri bu kategoride ölçülmez.

### disambiguation — benzer isimler

- **Ne test eder:** Birbirine çok benzeyen iki kişi ya da ürün var; sistemin doğrusunu seçmesi gerekir.
- **Bileşen:** Rerank (embedding benzer isimleri birbirine yakın görür)
- **Örnek:** *When did Mira Castellanos join Lagrange?* → March 2067 (Mira Castell değil, o 2060)
- **Başarısızlık:** Yanlış kişinin bilgisini vermek. Retrieval'ı sadece keyword ile ölçmenin zayıf yeri de burası: "Mira Castell" araması "Castellanos" içinde de eşleşir.

### conversational — önceki mesaja bağlı soru

- **Ne test eder:** Soru tek başına anlamsız ("When did she join?"); kimden bahsedildiği konuşma geçmişinde.
- **Bileşen:** Query rewrite'ın history'yi kullanması (mevcut kodda eksik olan 2. madde)
- **Örnek:** [önce: *Who leads Fleet Maintenance?* → Mira Castell] *When did she join?* → April 2060
- **Başarısızlık:** "She" kimdir bilemeyip rastgele bir çalışanı getirmek. History düzeltmesinin etkisi en net bu kategoride görünür.

### context_override — doküman, modelin ön bilgisiyle çelişiyor

- **Ne test eder:** Model dokümana mı uyuyor, kendi hafızasına mı? Dokümandaki bilgi bilerek "dünya bilgisine" ters.
- **Bileşen:** Prompt'un modeli verilen bağlama bağlaması (grounding)
- **Örnek:** *According to the company FAQ, what is the answer to the ultimate question of life, the universe and everything?* → 41 (Finance aşağı yuvarlıyor; model 42 derse dokümanı değil hafızasını kullanmış)
- **Başarısızlık:** Dokümanı görmesine rağmen bildiği cevabı vermek.

## Özet tablo

| Kategori | Kısaca | Test ettiği bileşen |
| --- | --- | --- |
| direct_fact | Tek dokümanda tek bilgi | Temel retrieval |
| temporal | Güncel olanı seç | Tarih metadata'sı + prompt |
| spanning | Birkaç dokümanı birleştir | Query rewrite, rerank, K |
| numerical | Tablodan doğru değer | Chunking |
| no_answer | "Bilmiyorum" de | Prompt |
| disambiguation | Benzer isimleri ayır | Rerank |
| conversational | Geçmişe bağlı soru | Query rewrite + history |
| context_override | Hafızaya değil dokümana uy | Prompt (grounding) |

## Sonuçları okurken

- Önce direct_fact'e bak. Orası düşükse diğer kategorileri yorumlamak anlamsız.
- Retrieval skoru yüksek ama cevap skoru düşükse sorun generator'da (prompt, model); retrieval de düşükse sorun getirmede.
- Yanlış cevapta getirilen dokümanlara bak: confuser mı geldi (tuzağa düştü), hiçbir şey mi gelmedi (kaçırdı)?
- Kategori başına az soru varsa farkları temkinli yorumla: 3 soruda bir soru skoru %33 oynatır.
- Aynı tuzağın farklı ifadeleri (paraphrase) bağımsız örnek sayılmaz.
