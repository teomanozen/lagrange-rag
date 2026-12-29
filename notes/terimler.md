# Terimler: ölçüme bakarken yanında dursun

Grafikte ya da terminalde bir kelimeye takılınca buraya bak. Örneklerin hepsi kendi test sorularımızdan; puanlar R03 ölçümünden (sade sistem, 29 Aralık 2026).

**İçindekiler:** [Sistem nasıl çalışıyor](#sistem-nasıl-çalışıyor) · [Metrikler](#metrikler) · [Bir soruyu baştan sona okuyalım](#bir-soruyu-baştan-sona-okuyalım) · [Grafiği okuma](#grafiği-okuma) · [Soru kategorileri](#soru-kategorileri) · [Deney kodları](#deney-kodları) · [Diğer kelimeler](#diğer-kelimeler)

---

## Sistem nasıl çalışıyor

```mermaid
flowchart TD
    A["Soru"] --> B["Rewrite<br/>soruyu geçmişe bakarak yeniden yazar"]
    A --> C["Arama<br/>153 parçadan en yakın 20 tanesi"]
    B --> C
    C --> D["Rerank<br/>parçaları yeniden sıralar"]
    D --> E["İlk 3 parça"]
    E --> F["Cevap modeli"]
    F --> G["Cevap"]
    E -.-> H(["Arama metrikleri<br/>doc recall, MRR, nDCG, keyword coverage"])
    G -.-> I(["Cevap metrikleri<br/>accuracy, completeness, relevance"])
```

Rewrite ve rerank açılıp kapatılabilir. Deneylerde yaptığımız tam olarak bu: birini aç, puan değişti mi bak.

---

## Metrikler

Metrik, bir şeyin ne kadar iyi gittiğini söyleyen sayıdır. İki ayrı yerde ölçüyoruz: **arama** doğru parçayı buldu mu, **cevap** doğru çıktı mı.

### Arama metrikleri

| Metrik | Hangi soruya cevap verir? | En kötü → en iyi |
|---|---|---|
| **Doc recall** | Gereken belgelerin yüzde kaçı geldi? | %0 → %100 |
| **MRR** | Cevabın anahtar kelimesi kaçıncı parçada? | 0 → 1 |
| **nDCG** | Anahtar kelimeyi içeren parçalar üst sıralarda mı? | 0 → 1 |
| **Keyword coverage** | Anahtar kelimelerin yüzde kaçı geldi? | %0 → %100 |

**MRR nasıl hesaplanır?** Kelimenin ilk geçtiği parçanın sırasına bakılır, 1 o sayıya bölünür:

| İlk geçtiği parça | 1. | 2. | 3. | hiç yok |
|---|---|---|---|---|
| Puan | 1.00 | 0.50 | 0.33 | 0 |

Bir sorunun birden çok anahtar kelimesi varsa puanların ortalaması alınır.

> [!WARNING]
> **MRR belgeye değil kelimeye bakar.** "Mira Castell" kelimesi "Mira Castellanos" belgesinde de geçiyor sayılır. Bu yüzden MRR'yi hep doc recall ile birlikte oku.

**nDCG** de sıraya bakar. R03'te MRR ile neredeyse aynı hareket etti, bu yüzden grafikte yok.

### Cevap metrikleri

Bunları başka bir LLM (**judge**) verir: üretilen cevabı, elimizdeki doğru cevapla karşılaştırır.

| Metrik | Hangi soruya cevap verir? | En kötü → en iyi |
|---|---|---|
| **Accuracy** | Sorulan şeye verilen cevap doğru mu? | 1 → 5 |
| **Completeness** | Sorulan her şey cevaplandı mı? | 1 → 5 |
| **Relevance** | Gereksiz ayrıntı var mı? (5 = hiç yok) | 1 → 5 |

Cevap belgelerde varken sistem "bilmiyorum" derse accuracy 1 olur.

---

## Bir soruyu baştan sona okuyalım

- **Soru (D1):** *When did Mira Castellanos join Lagrange?*
- **Doğru cevap:** March 2067

Aramanın getirdiği 3 parça:

| Sıra | Hangi belgeden geldi | İşe yarıyor mu? |
|---|---|---|
| 1 | `tomas-reyes.md` | Hayır, başka bir çalışan |
| 2 | `mira-castell.md` | Hayır, adı benzeyen başka biri |
| 3 | `mira-castellanos.md` | **Evet** |

Puanlar:

- **Doc recall %100.** Gereken tek belge geldi.
- **MRR 0.33.** Ama ancak 3. sırada (1 ÷ 3).
- **Accuracy 5.** Model doğru parçayı görüp doğru tarihi söyledi.

Cevap doğru, ama kıl payı: belge bir sıra daha aşağıda olsaydı modele hiç gitmeyecekti. Bunu bize yalnız MRR gösteriyor.

---

## Grafiği okuma

Üç panel, üç soru: **doc recall** belge geldi mi, **MRR** üstte mi, **accuracy** cevap doğru mu.

| Ne görüyorsun? | Ne demek? | Örnek |
|---|---|---|
| Üçü de yüksek | Sorun yok | T1: Lunar Line fiyatı |
| Recall ve accuracy yüksek, MRR düşük | Cevap doğru ama kıl payı | D1: yukarıdaki örnek |
| Üçü de düşük | Arama belgeyi bulamadı | C2: "When did she join?" |
| Recall yüksek, accuracy düşük | Doğru belge geldi ama cevabın olduğu parça gelmedi, ya da model yanlış okudu | D5: olay raporu geldi, kök nedenin yazdığı parça gelmedi |

> [!TIP]
> Kategorinin yanındaki sayı soru sayısıdır. 8 soruluk bir kategoride tek bir soru 1'den 5'e çıkarsa ortalama 0.5 oynar. Küçük farklara hemen inanma.

---

## Soru kategorileri

Kategori bir metrik değil, **soru türüdür**. Her tür sistemin başka bir yerini zorlar.

| Kategori | Soru sayısı | Zorluğu ne? | Örnek soru → doğru cevap | En çok ne yardım eder? |
|---|:---:|---|---|---|
| `direct_fact` | 55 | Yok, en kolay grup | *What is Priyanka Nair's role?* → CEO | Temel arama |
| `temporal` | 8 | Eski ve yeni bilgi çelişiyor | *Current Lunar Line price per kg?* → 3,650 (eski broşürde 4,200) | Belge tarihi, prompt |
| `spanning` | 8 | Cevap birkaç belgeye dağılmış | *Who leads the team that owns the system behind INC-2070-014?* → Jonas Lindqvist | Rewrite, rerank, parça sayısı |
| `numerical` | 6 | Tablodan doğru satırı seçmek | *Priority price per kg for a 25 kg package?* → 210 | Chunking |
| `no_answer` | 8 | Cevap belgelerde yok | *Does Lagrange ship to Jupiter?* → "Bilmiyorum" demeli | Prompt |
| `disambiguation` | 6 | Birbirine benzeyen isimler | *When did Mira Castellanos join?* → 2067 (Mira Castell değil) | Rerank |
| `conversational` | 8 | Soru önceki mesaja bağlı | *When did she join?* → April 2060 | Rewrite |
| `context_override` | 5 | Belge, modelin bildiğiyle çelişiyor | *Hayatın, evrenin ve her şeyin cevabı?* → 41 (model 42 bilir) | Prompt |

**`conversational` biraz daha açık:**

> **Kullanıcı:** Who leads Fleet Maintenance?
>
> **Sistem:** Mira Castell.
>
> **Kullanıcı:** When did *she* join?

Arama yalnız son cümleyi görürse "she"nin kim olduğunu bilemez ve rastgele çalışanlar getirir. Rewrite cümleyi "When did Mira Castell join Lagrange Logistics?" yapar, arama artık kimi arayacağını bilir.

**`spanning` biraz daha açık:** Cevaba zincirle ulaşılır. Olay INC-2070-014 → sorunlu sistem Pathfinder → sahibi Platform Engineering → lideri Jonas Lindqvist. Halkalardan biri gelmezse cevap çıkmaz.

Her kategorinin ayrıntısı: [test-kategorileri.md](test-kategorileri.md)

---

## Deney kodları

**R** serisinde parçaları tek tek **ekleriz**. Bir satırın üsttekinden farkı, eklenen parçanın katkısıdır.

| Kod | Sistem |
|---|---|
| R01 | RAG yok, model yalnız kendi bildiğiyle cevaplar |
| R02 | Belgeler sabit boyda bölünmüş, sade arama |
| R03 | Belgeleri LLM bölmüş, sade arama |
| R04 | R03 + rewrite |
| R05 | R04 + rerank |
| R06 | R05 + type routing (tam sistem) |

**L** serisinde (L01-L04) tersini yaparız: tam sistemden tek parça **çıkarırız**. Puan düşerse o parça gerçekten gerekliymiş.

Sonuçlar `deney-tablosu.csv` içinde, yorumlar [DENEY-RAPORU.md](DENEY-RAPORU.md) içinde.

---

## Diğer kelimeler

| Kelime | Anlamı |
|---|---|
| **RAG** | Modele cevaptan önce ilgili belgeleri bulup vermek |
| **Chunk (parça)** | Belgenin aranabilir küçük bölümü. Bizde 65 belge, 153 parça var |
| **Chunking** | Belgeyi parçalara bölme işi |
| **Embedding** | Metnin anlamını temsil eden sayı dizisi. Anlamı yakın metinlerin sayıları da yakındır, arama buna bakar |
| **Rewrite** | Soruyu aramadan önce, geçmişe bakarak kendi başına anlaşılır hale getirmek |
| **Rerank** | Aramanın getirdiği parçaları bir LLM'e yeniden sıralatmak |
| **Type routing** | Önce hangi belge türüne bakılacağını seçmek (çalışan, sözleşme, ürün…). Henüz yazılmadı |
| **K** | Kaç parça alındığı. Arama 20 getirir, modele ilk 3'ü gider |
| **Judge** | Cevapları puanlayan LLM |
| **Confuser** | İlgili görünen ama yanlış cevaba götüren belge |
| **Ablation** | Bir parçayı açıp kapatarak katkısını ölçmek. R ve L serileri budur |
| **Baseline** | Karşılaştırmanın başladığı en sade sistem |
| **Tavan etkisi** | Puan zaten en üste yakınsa iyileşmenin görünmemesi. Bu yüzden 10 parçadan 3'e indik |
