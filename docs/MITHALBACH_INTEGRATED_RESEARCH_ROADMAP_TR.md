# MITHalbach bütünleşik araştırma ve mühendislik yol haritası

**Belge sürümü:** 1.0  
**Tarih:** 18 Aralık 2026  
**Hedef dal:** \`virtual-lab-development\`  
**Durum:** Araştırma kapsamı ve geliştirme planı; yeni enerji sistemi henüz uygulanmış veya doğrulanmış değildir.

## 1. Amaç ve kapsam

MITHalbach'ın mevcut yazılım araştırması, sonlu boyutlu kalıcı mıknatısların manyetik alanını fiziksel olarak yorumlanabilir modellerle hesaplamak, parametreleri tanımlamak, belirsizlikleri incelemek ve doğrulanmış tek-mıknatıs modellerini çoklu mıknatıs/Halbach geometrilerine taşımaktır.

18 Aralık 2026 tarihinde buna ikinci, üst düzey bir mühendislik araştırma hattı eklenmiştir: rüzgâr enerjisini eş eksenli manyetik dişli üzerinden jeneratöre aktaran, MPPT ile otonom biçimde kontrol edilen bir enerji dönüşüm sisteminin hesaplamalı tasarımı.

Bu iki hat birbirine bağlıdır; ancak aynı kanıt düzeyinde değildir:

- **Mevcut sanal laboratuvar:** sonlu prizma alanı, kalibrasyon/transfer iş akışları, çoklu mıknatıs ve Halbach geometrisi/optimizasyonu için yazılım ve sayısal doğrulama altyapısıdır.
- **Yeni enerji sistemi araştırması:** rüzgâr türbini, manyetik dişli, jeneratör, güç elektroniği, kontrol, çoklu-fizik ve yıllık net enerji hesabını kapsayan planlanan uygulama hattıdır.
- Yeni rüzgâr türbini, PMSG, MPPT, atomistik/mikromanyetik parametre aktarımı ve bütünleşik enerji modeli bu belge yayımlandığı anda tamamlanmış özellikler olarak sunulamaz.

Amaç, yalnızca çok sayıda fizik denklemini bir araya getirmek değildir. Amaç, her alt modelin geçerlilik alanını tanımlamak, modüller arasında tutarlı veri ve güç aktarımı kurmak, her iddiayı bağımsız referanslarla sınamak ve sonuçları belirsizlikleriyle raporlamaktır.

## 2. 18.12.2026 kapsam kararı: deniz akıntısından rüzgâra geçiş

Önceki konseptte enerji kaynağı deniz akıntısıydı. Güncel referans mimaride birincil kaynak rüzgârdır.

**Yeni referans mimari:**

1. Üç kanatlı yatay eksenli rüzgâr türbini (HAWT).
2. Göbek, ana mil, ana rulmanlar ve taşıyıcı gövde.
3. Sabit ferromanyetik modülatörlü, iki hareketli kalıcı mıknatıslı rotordan oluşan eş eksenli manyetik dişli (CMG).
4. Kalıcı mıknatıslı senkron jeneratör (PMSG) için başlangıç referansı.
5. Doğrultucu, DC bağlantı hattı, DC-DC dönüştürücü/inverter ve elektriksel yük.
6. Otonom MPPT, pitch ve güvenlik kontrolü.
7. İsteğe bağlı araştırma kolu: etkin manyetik akı/tork kapasitesini yönetmek üzere yardımcı uyartım sargıları.

Üç kanatlı HAWT, başlangıç karşılaştırma tasarımıdır; bütün saha ve güç sınıfları için kanıtlanmış optimum değildir. Rotor çapı, hub yüksekliği, profil, kanat sayısı, nominal güç ve rüzgâr sahası henüz dondurulmuş değildir.

### 2.1. Rüzgârın seçilme gerekçesi ve sınırı

Hava yoğunluğunun su yoğunluğundan düşük olması nedeniyle aynı hız ve aynı süpürme alanındaki ham kinetik güç daha düşüktür. Buna karşılık rüzgâr teknolojisi daha olgun bir tedarik, kurulum ve bakım ekosistemine sahiptir. Deniz akıntısı için yüksek yoğunluk avantajı; düşük ve saha-bağımlı akıntı hızı, su altı bakım, korozyon ve biyolojik birikme maliyetleriyle birlikte değerlendirilmelidir.

Bu nedenle rüzgâra geçiş, her coğrafyada rüzgârın denizden üstün olduğunun kanıtı değildir. Bu, MITHalbach için seçilmiş yeni referans senaryodur. Antalya veya başka bir saha için karar, rotor göbek yüksekliğinde ölçülmüş/yeniden analiz edilmiş uzun dönemli rüzgâr zaman serisi, türbin güç eğrisi ve yıllık net enerji hesabıyla verilecektir. Ortalama rüzgâr hızının küpü, zaman içindeki hız küplerinin ortalaması yerine kullanılamaz.

## 3. Bilimsel model hiyerarşisi: atomdan sisteme

Her ölçek, bir üst ölçeğe yalnızca gerekli ve doğrulanmış parametreleri aktarır. Her atomu ve elektronu tek tek çözmek zorunlu değildir.

### 3.1. Atomik ve kuantum-kimyasal katman

Araştırma gerektiğinde şunları kapsar:
- Elektronik yapı ve elektron yoğunluğu.
- Spin, spin-yörünge etkileşimi ve değişim etkileşimi.
- Kristal kafes, faz ve kimyasal bağlanma.
- Kristal manyetik anizotropinin atomik kökeni.
- DFT/atomistik hesaplardan makroskopik parametrelere aktarım.

Kuantum hesapları, yalnızca malzeme parametresi için gerçek bir veri boşluğu varsa veya yeni malzeme iddiası araştırılıyorsa açılmalıdır. Ticari bir NdFeB mıknatısın bütün özelliklerini sıfırdan atom atom hesaplamak varsayılan yaklaşım değildir. Üretici veri sayfaları, standartlar ve yayımlanmış karakterizasyon önce gelir.

### 3.2. Kristal ve mikromanyetik katman

Gerekli olduğunda temel parametreler:
- Doygunluk mıknatıslanması \(M_s\).
- Değişim sabiti \(A_{\mathrm{ex}}\).
- Anizotropi sabiti \(K_1\) ve kolay eksen.
- Sönüm parametresi \(\alpha\).
- Remanans, koersivite ve sıcaklık katsayıları.

Landau-Lifshitz-Gilbert (LLG) modeli, uygun işaret ve birim konvansiyonuyla uygulanır. Değişim, anizotropi, Zeeman ve demanyetizasyon enerji terimleri tanımlanır. Hücre boyutu, sınır koşulları, sıcaklık ve yakınsama analizi olmadan mikromanyetik çıktı kabul edilmez.

### 3.3. Makroskopik mıknatıs ve elektromanyetik katman

Malzeme özellikleri sonlu mıknatıs modeline aktarılır. Başlıca çıktılar:
- Üç bileşenli manyetik alan \(B_x,B_y,B_z\).
- Hava aralığı alan harmonikleri.
- Kaçak akı.
- Manyetik kuvvet ve tork.
- Sıcaklık ve malzeme durumuna bağlı davranış.

Mevcut prizma çözücüleri, temel olarak tekdüze mıknatıslanma varsayımına dayanır. Gerçek bir mıknatısın domen yapısı, köşe pahı, sıcaklık, geri dönüş eğrisi ve sensör hacim ortalaması otomatik olarak kapsanmaz.

### 3.4. Mekanik, aerodinamik ve elektriksel katman

Elektromanyetik tork, rotor/mil/rulman sisteminin dinamiğine; rüzgâr türbini aerodinamik torku mekanik girişe; jeneratör ve dönüştürücü modelleri elektriksel çıkışa bağlanır. Sıcaklık, kayıp ve kontrol etkileri kademeli olarak eklenir.

## 4. Güncellenmiş ana yol haritası

Aşağıdaki aşamalar bağımlılık sırasına göre düzenlenmiştir. Bir aşama, yalnızca kod yazıldığı için değil, kabul kapısı ve kanıtı sağlandığında tamamlanır.

### Aşama 0 - Sistem gereksinimleri, kaynaklar ve referans tasarım
- Rüzgâr kaynağını, sistem sınırını, referans HAWT-CMG-PMSG mimarisini tanımla.
- Hub yüksekliği, saha, rüzgâr zaman serisi, zaman çözünürlüğü ve veri kökenini kaydet.
- SI birimleri, koordinat sistemleri, pozitif dönme yönü, açı sıfırı ve mıknatıslanma vektörü konvansiyonlarını dondur.
- İç rotor, dış rotor ve modülatörün görevlerini ve mekanik bağlantılarını açıkça tanımla.
- Doğrudan tahrik, mekanik dişli, pasif CMG ve isteğe bağlı aktif CMG karşılaştırmalarını aynı sistem sınırlarında planla.
- Her iddia için önceden kabul kriteri ve bağımsız doğrulama yöntemi belirle.

**Kabul:** Sistem sınırları, referans koşullar, kaynak verileri, koordinat/işaret kuralları ve karşılaştırma ölçütleri yazılı ve sürümlü olmalıdır.

### Aşama 1 - Atomik, kimyasal ve malzeme parametreleri
- Mıknatısın tam kalite kodunu ve üretici veri sayfasını doğrula.
- NdFeB faz/kristal yapısı ve kimyasal bileşimini kaynaklandır.
- \(B_r(T)\), \(H_{cJ}(T)\), geri dönüş geçirgenliği, yoğunluk, özdirenç ve ısıl özellikleri kaydet.
- Çelik rotor/modülatör için doğrusal olmayan B-H eğrisi ve elektriksel iletkenlik edin.
- Mikromanyetik model açılırsa \(M_s,A_{\mathrm{ex}},K_1,\alpha\) ve kolay eksen verilerini kaynaklandır.
- DFT/atomistik hesabı yalnızca gerekçeli parametre boşluğu veya yeni malzeme hipotezi varsa kullan.
- Her veriye köken etiketi ver: ölçülmüş, üretici verisi, standart, literatür, kalibre edilmiş veya varsayım.

**Kabul:** Kaynak, birim, sıcaklık aralığı, belirsizlik, geçerlilik ve model eşlemesi içeren malzeme kayıt defteri.

### Aşama 2 - Sonlu mıknatıs alan modeli ve sayısal doğrulama
- Analitik prizma, altı yüzey integrali ve bağımsız hacim integrali yöntemlerini koru.
- Dönmüş prizma FEM geometrisini ve bağımsız FEM kıyasını geliştir.
- Ağ inceltme, dış sınır hassasiyeti, geometri ve koordinat dönüşümü testleri yap.
- Tekdüze mıknatıslanma varsayımının kapsamını açıkla.
- Gerçek Hall-probe ölçümü olmadığı sürece fiziksel doğrulama kapısını BLOKLU tut.

**Kabul:** Her çözücü için denklem, birim, varsayım, tekillik/kenar davranışı, yakınsama ve bağımsız sayısal karşılaştırma raporu.

### Aşama 3 - Çoklu mıknatıs, Halbach geometrisi ve açı optimizasyonu
- Mıknatıs başına konum, boyut, yönelim matrisi ve mıknatıslanma vektörünü bağımsız kaydet.
- Çakışma, hedef/kaçak alan bölgesi, koordinat dönüşümü ve sürekli boşluk denetimi yap.
- Standart Halbach başlangıcı ile değişken açılı adayları eşit sayısal çözünürlükte kıyasla.
- Koordinat araması, çoklu başlangıç ve diferansiyel evrimi eşit hesaplama bütçesinde karşılaştır.
- Hedef/kaçak alan oranı, homojenlik, yön sapması, gradyan, tork ve kayıp metriklerini ayrı raporla.
- Pareto kümesi kullan; tek ağırlıklı skorun tercih modeli olduğunu belirt.
- Tolerans dağılımları ölçülmediyse Monte Carlo sonuçlarını varsayıma koşullu olarak sun.

**Kabul:** Dondurulmuş başlangıç tasarımı, eşit bütçeli karşılaştırma, çoklu tohum, çözünürlük merdiveni, Pareto raporu ve gerekçeli tolerans modeli.

### Aşama 4 - Eş eksenli manyetik dişlinin elektromanyetik tasarımı
- İki hareketli mıknatıslı rotor ve sabit ferromanyetik modülatör topolojisini kesinleştir.
- Hangi rotorun giriş/çıkış olduğunu, dönüş işaretlerini ve açısal referansları tanımla.
- Her segment için merkez açı, genişlik, mıknatıslanma vektörü ve fazı açıkça kaydet.
- Kutup sayısı/harmonik ilişkisini ve senkron yörüngeyi bağımsız türetimle doğrula.
- 2B polar çözücüde radyal/açısal ağ, dış sınır ve hava aralığı çözünürlüğünü incele.
- Maxwell gerilme konturlarının hava aralığı içindeki konum değişimine duyarlılığını ölç.
- Rotor torklarını bağımsız hesapla; ideal oranı sonradan zorla uygulatma.
- 3B magnetostatik rotor konum taramasına, uygun doğrulama sonrasında zaman bağımlı kayıp/eddy-current modeline geç.
- Gerçek B-H, doygunluk ve 3B uç etkilerini gerekli model seviyesinde ekle.
- Pasif PM, yardımcı sargılı aktif CMG ve mekanik referansı karşılaştır.

**Kabul:** Geometri ve faz kaynağı, kinematik, alan yakınsaması, tork kontur değişmezliği, işaretli tork/güç dengesi ve bağımsız benchmark kapıları kapanmadan kutup adayı nihai tasarım seçimine geçmez.

### Aşama 4A - CMG çözümleyicisi için G0-G7 doğrulama kapıları
- **G0 Kaynak/ mıknatıslanma:** Kaynak şekli, her segmentin vektörü, açı sıfırı ve fazlar belgelenir. Kaynak belirsizse senaryo varsayım olarak kalır.
- **G1 Geometri-ağ:** Radyal aralıklar, katman kalınlıkları, hava boşlukları, kesit alanı ve hücre maskeleri doğrulanır.
- **G2 Ağ yakınsaması:** Radyal ve açısal inceltme ayrı, sonra birlikte yapılır. Tork ve ana hava aralığı harmonikleri gibi mühendislik çıktıları karşılaştırılır.
- **G3 Dış sınır:** Hava bölgesi boyutu büyütülür; alan, tork ve kuvvet değişimi raporlanır.
- **G4 Gerilme konturu:** Maxwell gerilme tensörü konturu yalnızca hava aralığında dolaştırılır; tork/kuvvet kontur duyarlılığı gösterilir.
- **G5 Kinematik:** Sabit modülatör için seçilen harmonik konvansiyonunda senkron rotor konumu ve hız ilişkisi uygulanır.
- **G6 Tork/güç dengesi:** İç ve dış rotor torkları işaretli hesaplanır; ideal durumda mekanik güç dengesi kapanır. Hareketli modülatörde onun tork ve gücü de eklenir.
- **G7 Bağımsız kıyas:** Aynı geometri, malzeme, faz, uzunluk ve sınır koşullarıyla yayınlanmış analitik/FEM referanslarıyla karşılaştırılır.

Depoda yer alan 2024 CMG doğrulama protokolündeki örnek tarama eşikleri (ör. son iki ağ seviyesinde ortalama tork ve temel harmoniklerde yüzde 1'den küçük değişim; dış sınır duyarlılığında yüzde 1; işaretli ideal güç dengesinde yüzde 1) **proje için önerilmiş tarama kriterleridir; evrensel fizik yasaları değildir.** Eşikler sonuçlar görülmeden önce kaydedilmeli ve gerekçelendirilmelidir.

### Aşama 5 - Mekanik aktarım ve rotor dinamiği
- Rotor, göbek, mil, rulman, kaplin ve gövde geometrisini kur.
- Rüzgâr itki/radyal kuvvetlerini CMG yataklarına uygunsuz biçimde yüklememek için taşıyıcı yük yolunu tasarla.
- Merkezkaç yükü, eğilme, burulma, gerilme, yatak ömrü, titreşim, rezonans ve yorulma hesaplarını yap.
- İç/dış rotorun bağımsız hareketini ve senkronizasyonu modelle.
- Mıknatıs tutucuları ve gövde emniyetini değerlendir.

**Kabul:** Yük spektrumu, malzeme verisi, emniyet katsayısı, yatak ömrü, rotor dinamiği ve güvenli hız/tork sınırları tanımlanmış olmalıdır.

### Aşama 6 - Kayıplar, termal model ve çevresel dayanım
- Mıknatıs/iletkenlerde girdap akımı ve histerezis kayıpları.
- Modülatör/çelikte demir kayıpları ve doygunluk.
- Jeneratör bakır ve demir kayıpları.
- Rulman, rüzgâr/hava sürtünmesi ve mekanik kayıplar.
- Güç elektroniği iletim/anahtarlama kayıpları.
- Isıl iletim, taşınım, radyasyon ve sıcaklık bağımlı malzeme parametreleri.
- NdFeB geri dönüş eğrisi, geri dönüşsüz demanyetizasyon ve sıcaklık sınırları.
- Kıyı ortamında tuz aerosolleri, oksidasyon ve kaplamalar.

**Kabul:** Bileşen başına kayıp haritası ve sıcaklık aralığı; aynı kaybın iki verim katsayısında çifte sayılmadığı bir enerji bilançosu.

### Aşama 7 - Rüzgâr türbini ve BEM
- Uzun dönemli rüzgâr zaman serisini rotor göbek yüksekliğine taşı.
- Hava yoğunluğunu basınç/sıcaklık/nemden belirle.
- Kanat profili polarlarını uygun Reynolds aralıklarında edin.
- Kord, burulma ve pitch dağılımını tanımla.
- BEM'de eksenel/teğetsel indüksiyonu iteratif çöz.
- Prandtl uç/kök kayıpları ve yüksek indüksiyon düzeltmelerini ekle.
- Türbülans, dinamik stall, yaw ve kesme profilini kapsam sınırına göre değerlendir.
- Rotor güç, tork, itki ve güç eğrisini oluştur.
- Yapısal kanat dayanımı ve pitch/güvenlik davranışını bağla.

**Kabul:** Açık bir BEM uygulaması, polar kaynağı, yakınsama testleri ve bilinen bir referans türbin/benchmark ile karşılaştırma.

### Aşama 8 - PMSG, dönüştürücü ve elektriksel model
- PMSG kutup sayısı, akı bağlantısı, sargı ve stator/rotor parametreleri.
- Akım, gerilim, elektromanyetik tork ve elektriksel frekans.
- Bakır, demir ve mıknatıs kayıpları.
- Doğrultucu, DC bağlantı, DC-DC dönüştürücü ve inverter.
- Jeneratör çalışma haritası ve nominal sınırlar.
- Elektriksel yük, depolama veya şebeke arayüzü.

**Kabul:** Mekanik giriş gücü ile elektriksel çıkışın kayıplarla tutarlı olduğu, çalışma noktasına bağlı verim haritası.

### Aşama 9 - Otonom MPPT, pitch, koruma ve aktif manyetik kontrol
- Sensörlerden rüzgâr hızı, rotor/jeneratör devri, akım, gerilim, sıcaklık ve titreşim ölç.
- Optimum uç hız oranı veya güç haritasından referans hız/tork üret.
- Güç elektroniğiyle jeneratör elektromanyetik karşı torkunu ayarla.
- Nominal güç üstünde pitch/güç sınırlama; cut-in altı ve cut-out üstü güvenli durum.
- Senkronizasyon, aşırı tork, aşırı hız, sıcaklık ve titreşim korumaları.
- Yardımcı sargılı aktif manyetik uyartımı ayrı tasarım alternatifi olarak incele.

MPPT, mıknatıs yönünü fiziksel olarak değiştirmez ve enerji üretmez. Türbinin optimum aerodinamik çalışma noktasını takip etmek için jeneratörün karşı torkunu güç elektroniği üzerinden yönetir. Yardımcı sargı kontrolü ise ayrı bir elektromanyetik alt sistemdir; MPPT ile eş anlamlı değildir.

**Kabul:** Kapalı çevrim kontrol benzetimi, değişken rüzgâr profili, geçici rejim, kararlılık, güç/tork sınırı, sensör hatası ve güvenli durdurma testleri.

### Aşama 10 - Çoklu fizik entegrasyonu, global tasarım araması ve nihai rapor
- Malzeme → mikromanyetik → sonlu mıknatıs → CMG → mekanik → jeneratör → güç elektroniği zincirini kur.
- Rüzgâr BEM, pitch ve MPPT'yi aynı zaman/enerji bilançosunda birleştir.
- Termal ve mekanik geri beslemeleri kademeli ekle.
- Doğrudan tahrik, mekanik dişli, pasif CMG ve aktif CMG'yi eşit rüzgâr, rotor alanı, nominal güç, yük ve sistem sınırlarında kıyasla.
- Tasarım ve kontrol değişkenleri için çok amaçlı arama yürüt.
- Belirsizlik, duyarlılık, çözünürlük ve hesaplama maliyetini raporla.
- Kaynak, konfigürasyon, kod revizyonu, hesaplama ayarları ve sonuç hash'lerini arşivle.

**Ana hedef:** \(\max E_{\mathrm{net,annual}}\). Tork dalgalanması, kütle, hacim, sıcaklık, yapısal dayanım, güvenlik, maliyet ve üretilebilirlik kısıtları bu hedefe eşlik eder.

**Kabul:** Her modül kendi benchmark kapısından geçmiş; ortak güç dengesi ve zaman adımı/çözüm yakınsaması gösterilmiş; yıllık net enerji belirsizlik aralığıyla raporlanmış olmalıdır.

## 5. Tasarım kararları ve henüz çözülmemiş konular

### 5.1. Manyetik dişli kutup sayısı uyuşmazlığı

Depodaki belgelerde en az iki ayrı araştırma referansı bulunur:
- CMG Phase 0.2 doğrulama protokolünde \(p_i=2\), \(p_o=5\), \(Q=7\), hız oranı \(\omega_i/\omega_o=-5/2\).
- 3D transient model taslağında \(p_i=3\), \(p_o=14\), \(Q=17\), hız oranı \(\omega_i/\omega_o=-14/3\).

Bunlar tek bir nihai MITHalbach tasarımı değildir. Kaynak geometri, mıknatıslanma vektörleri, fazlar, aktif uzunluk, malzeme ve kinematik bağımsız olarak uzlaştırılmadan bir kutup dizilimi seçilmeyecektir.

### 5.2. Pasif ve aktif manyetik dişli

Pasif kalıcı mıknatıslı CMG temel karşılaştırmadır. Yardımcı uyartım sargılı aktif CMG ileri araştırma koludur. Aktif sargılar tork kapasitesi/etkin alan kontrolü sunabilir; ancak bakır kaybı, sıcaklık, güç elektroniği ve kontrol karmaşıklığı ekler. Aktif tasarımın daha verimli olduğu varsayılmayacaktır.

### 5.3. Atomistik hesaplamanın sınırı

Kuantum kimyası tüm bileşenler için otomatik ön koşul değildir. Güvenilir üretici/standart/literatür parametreleri varsa makroskopik model doğrudan bu verilerle kurulabilir. DFT/atomistik hesap yalnızca yeni malzeme, parametre belirsizliği veya bilimsel araştırma sorusu bunu gerektirirse uygulanır.

## 6. Karşılaştırma protokolü: MITHalbach gerçekten ne kazandırıyor?

Dört sistem aynı sınır koşullarında karşılaştırılmalıdır:
1. Doğrudan tahrikli PMSG.
2. Geleneksel mekanik dişli + jeneratör.
3. Pasif kalıcı mıknatıslı CMG + jeneratör.
4. Aktif yardımcı sargılı CMG + jeneratör.

Kontrol edilmesi gerekenler:
- Aynı rüzgâr zaman serisi ve rotor süpürme alanı.
- Aynı nominal elektrik gücü ve jeneratör sınırları.
- Aynı güç elektroniği ve yardımcı tüketim sınırı.
- Aynı güvenlik ve kullanılabilirlik varsayımları.
- Kayıpların aynı sistem sınırında ve çifte sayılmadan hesaplanması.
- Yıllık net kWh, kapasite faktörü, tork dalgalanması, kütle/hacim, bakım ve maliyet.

Yalnızca daha yüksek tork veya daha yüksek manyetik alan, daha fazla yıllık elektrik enerjisi kanıtı değildir.

## 7. Kanıt sınıfları ve bilimsel dürüstlük

Her sonuç şu etiketlerden biriyle sınıflandırılmalıdır:
- **CODED:** Kodda uygulanmış.
- **UNIT_TESTED:** Birim testleri geçmiş.
- **NUMERICALLY_CROSS_CHECKED:** Bağımsız sayısal formülasyonlarla karşılaştırılmış.
- **FEM_EXECUTED / FEM_CONVERGED:** Gerçek çözücü çalıştırılmış ve tanımlı yakınsama kapısı geçmiş.
- **BENCHMARK_VALIDATED:** Bağımsız yayımlanmış/ölçülmüş referansla aynı varsayımlar altında karşılaştırılmış.
- **SYNTHETICALLY_TESTED:** Yapay verili iş akışı test edilmiş.
- **EXPERIMENTALLY_VALIDATED:** Gerçek fiziksel numune/sistem ölçümüyle doğrulanmış.
- **ASSUMPTION / HYPOTHESIS / UNKNOWN:** Varsayım, hipotez veya bilinmeyen.

Kod testi fiziksel doğrulama değildir. FEM yakınsaması gerçek mıknatıs ölçümü değildir. Birden fazla sayısal çözücünün anlaşması ortak malzeme varsayımını doğrulamaz. Optimizasyon algoritmasının yüksek skor bulması küresel optimum kanıtı değildir. Prototip/deney yoksa MITHalbach sisteminin gerçek elektrik çıktısı deneysel olarak doğrulanmış diye sunulamaz.

## 8. Önceliklendirilmiş iş paketleri

| Öncelik | İş paketi | Neden |
|---|---|---|
| P0 | Referans sistem sınırı, saha ve rüzgâr veri kaynağı | Sonraki hesapların girişini sabitler |
| P1 | CMG benchmark/konvansiyon uzlaştırması | Kutup sayısı ve kinematik hatasını engeller |
| P2 | Sonlu mıknatıs modeli için mevcut doğrulama boşlukları | Manyetik hesapların güvenilirliğini korur |
| P3 | Malzeme veri defteri ve çok ölçekli parametre köprüsü | Kimya/mikromanyetik modelin gerçek girdilerini belirler |
| P4 | CMG 2B G0-G7 ve 3B doğrulama basamakları | Tasarım seçiminden önce tork/güç modelini sınar |
| P5 | Rüzgâr BEM çözücüsü ve referans türbin kıyası | Mekanik giriş torku/devirini sağlar |
| P6 | Mekanik ve termal kayıp modelleri | Güvenlik ve net verim hesabını sağlar |
| P7 | PMSG ve güç elektroniği | Elektriksel çıktıyı hesaplar |
| P8 | MPPT ve güvenlik kontrolü | Değişken rüzgârda çalışma noktasını yönetir |
| P9 | Modüller arası entegrasyon ve enerji bilançosu | Çifte sayım ve uyumsuzluğu yakalar |
| P10 | Çok amaçlı tasarım araması, belirsizlik ve yıllık enerji | Nihai karşılaştırılabilir sonucu üretir |
| P11 | Kanıt dosyası, bağımsız inceleme ve rapor | Her iddiayı izlenebilir kılar |

## 9. Durdurma ve kabul koşulları

Aşağıdaki durumlarda ilerleme iddiası durdurulur:
- Birim, koordinat sistemi, işaret veya kaynak belirsizliği çözülmemişse.
- İki CMG kutup referansı kaynak/kinematik açısından uzlaştırılmamışsa.
- BEM çözümü yakınsamıyor veya polar verisi geçerli Reynolds aralığında değilse.
- Tork ve hız oranı bağımsız türetimle uyumsuzsa.
- Mekanik güç dengesi kapanmıyorsa.
- Kayıplar çifte sayılıyorsa.
- Malzeme verisi varsayım olduğu halde ölçülmüş gibi sunuluyorsa.
- Test verisi optimizasyona sızmışsa.
- Çözücü/ağ/zaman adımı değişimi mühendislik çıktısını kontrolsüz değiştiriyorsa.
- Bir sonuç yalnızca sentetik veri üzerinde başarılıysa fiziksel doğrulama iddiasına yükseltilmeye çalışılıyorsa.

Her formülün kaydı: fiziksel anlam, SI birimi, varsayımlar, geçerlilik sınırı ve doğrulama yöntemi.

## 10. Bu belgeyle birlikte tutulan depo belgeleri

- [Mevcut yazılım/araştırma durumu](PROJECT_STATE.md)
- [Mevcut sanal laboratuvar yazılım yol haritası](ROADMAP.md)
- [Bütünleşik sistem formül kayıt defteri](MITHALBACH_FORMULA_REGISTRY_TR.md)
- [Bağımlılık ve kanıt kapıları](VIRTUAL_LAB_ARCHITECTURE.md)
- [CMG Phase 0.2 birleşik doğrulama protokolü](CMG_PHASE0_2_UNIFIED_VERIFICATION_PROTOCOL.md)
- [CMG 2B çözümleyici denetimi](CMG_PHASE0_SOLVER_AUDIT.md)
- [3B zamana bağlı model taslağı](3D_TRANSIENT_MODEL_SPEC.md)
- [Ajan yürütme sözleşmesi](AGENT_EXECUTION_CONTRACT.md)
- [Nihai araştırma kabul ölçütleri](FINAL_RESEARCH_ACCEPTANCE.md)

Bu belge, mevcut sanal laboratuvar yazılım yol haritasını silmez veya geriye dönük olarak değiştirmez. Yeni rüzgâr enerjisi araştırma hattını ayrı ve açıkça "planlanan" kapsam olarak tanımlar.
