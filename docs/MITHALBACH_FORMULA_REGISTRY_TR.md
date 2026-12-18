# MITHalbach formül kayıt defteri

**Sürüm:** 1.0  
**Tarih:** 18 Aralık 2026  
**Kapsam:** Rüzgâr türbini + eş eksenli manyetik dişli + PMSG + güç elektroniği + otonom MPPT.

> Bu belge bir teorik formül iskeletidir. Denklemler, nihai uygulamada seçilen koordinat/işaret konvansiyonu, malzeme modeli ve sınır koşulları ile tutarlılaştırılmalıdır. Formülün belgede bulunması kodda uygulandığı veya fiziksel olarak doğrulandığı anlamına gelmez.

## 1. Sembol ve birim disiplini

| Sembol | Anlam | SI birimi |
|---|---|---|
| \(\rho\) | Akışkan yoğunluğu | kg/m³ |
| \(A\) | Rotor süpürme alanı | m² |
| \(R\) | Rotor yarıçapı | m |
| \(V\) | Serbest akım rüzgâr hızı | m/s |
| \(\Omega,\omega\) | Açısal hız | rad/s |
| \(T,\tau\) | Tork | N·m |
| \(P\) | Güç | W |
| \(B\) | Manyetik akı yoğunluğu | T |
| \(H\) | Manyetik alan şiddeti | A/m |
| \(M\) | Mıknatıslanma | A/m |
| \(c\) | Kanat kord uzunluğu | m |
| \(\mu\) | Dinamik viskozite | Pa·s |
| \(Re\) | Reynolds sayısı | boyutsuz |
| \(C_p,C_T\) | Güç ve itki katsayısı | boyutsuz |
| \(\lambda\) | Uç hız oranı | boyutsuz |
| \(a,a'\) | Eksenel/teğetsel indüksiyon | boyutsuz |
| \(\eta\) | Verim | boyutsuz |

Tüm geometriler metre, alan T, tork N·m, güç W, zaman s ve sıcaklık K ile tutulmalıdır. Derece/radyan dönüşümleri açık olmalıdır.

## 2. Rüzgâr enerjisi ve atmosfer

### 2.1. Rotor alanı ve rüzgâr gücü

Yatay eksenli rotor için:

\[
A=\pi R^2
\]

Rüzgâr akımının rotor alanından geçen kinetik güç:

\[
P_{\mathrm{wind}}=\frac{1}{2}\rho_{\mathrm{air}} A V^3
\]

Bu, akışın taşıdığı güçtür; türbinin mekanik çıkışı değildir.

### 2.2. Hava yoğunluğu

Kuru hava için ideal gaz yaklaşımı:

\[
\rho_{\mathrm{air}}=\frac{p}{R_d T}
\]

\(R_d \approx 287.058\ \mathrm{J/(kg\,K)}\). \(p\) mutlak basınç (Pa), \(T\) mutlak sıcaklık (K) olmalıdır. Nem önemliyse kuru hava ve su buharı kısmi basınçlarından karışım yoğunluğu hesaplanmalıdır; kuru hava eşitliği nemli havaya doğrudan uygulanmamalıdır.

### 2.3. Göbek yüksekliğine rüzgâr düzeltmesi

İlk yaklaşım olan güç kanunu:

\[
V(h)=V_{\mathrm{ref}}\left(\frac{h}{h_{\mathrm{ref}}}\right)^\alpha
\]

\(\alpha\) evrensel sabit değildir; yüzey pürüzlülüğü, stabilite ve saha koşullarına bağlıdır. Birden çok yükseklikte saha verisi varsa ampirik dikey profil; pürüzlülük/stabilite biliniyorsa uygun logaritmik profil tercih edilebilir.

### 2.4. Türbülans şiddeti

\[
TI=\frac{\sigma_V}{\overline V}
\]

Örnekleme frekansı ve ortalama alma penceresi mutlaka belirtilmelidir. TI, enerji kadar değişken yük ve yorulma hesabı için de önemlidir.

## 3. BEM - kanat elemanı aerodinamiği

### 3.1. Uç hız oranı

\[
\lambda=\frac{\Omega R}{V},
\qquad
\lambda_r=\frac{\Omega r}{V}
\]

### 3.2. Bağıl hız ve akış açısı

Eksenel indüksiyon \(a\), teğetsel indüksiyon \(a'\) olarak tanımlandığında:

\[
W=\sqrt{[V(1-a)]^2+[\Omega r(1+a')]^2}
\]

\[
\phi=\tan^{-1}\left(\frac{V(1-a)}{\Omega r(1+a')}\right)
\]

### 3.3. Hücum açısı

Kanat burulma açısı \(\theta_{\mathrm{twist}}\) ve pitch açısı \(\beta\) için seçilen konvansiyon:

\[
\alpha=\phi-\theta_{\mathrm{twist}}-\beta
\]

Açıların işaretleri, koordinat ve pitch konvansiyonu kod ve dokümantasyonda açıkça sabitlenmelidir.

### 3.4. Reynolds sayısı

\[
Re=\frac{\rho_{\mathrm{air}} W c}{\mu_{\mathrm{air}}}
\]

Kullanılan \(C_L\) ve \(C_D\) polarları ilgili Reynolds sayısı, yüzey pürüzlülüğü ve hücum açısı aralığında geçerli olmalıdır.

### 3.5. Kaldırma ve sürükleme

Kanat sayısı değil, tek kanat elemanı için diferansiyel kuvvet:

\[
dL=\frac12\rho_{\mathrm{air}}W^2 C_L(\alpha,Re)c\,dr
\]

\[
dD=\frac12\rho_{\mathrm{air}}W^2 C_D(\alpha,Re)c\,dr
\]

\(N_b\) toplam kanat sayısı olmak üzere:

\[
dF_n=N_b(dL\cos\phi+dD\sin\phi)
\]

\[
dF_t=N_b(dL\sin\phi-dD\cos\phi)
\]

Bu işaretler kullanılan yerel kuvvet ve dönme yönü konvansiyonuyla doğrulanmalıdır.

### 3.6. Rotor torku, güç ve itki

\[
Q_{\mathrm{aero}}=\int_{r_h}^{R}r\,dF_t
\]

\[
P_{\mathrm{aero}}=Q_{\mathrm{aero}}\Omega
\]

\[
T_{\mathrm{thrust}}=\int_{r_h}^{R}dF_n
\]

Burada \(r_h\) göbek yarıçapıdır. Kök bölgesi ve hub kayıpları seçilen BEM modeline uygun ele alınmalıdır.

### 3.7. Momentum teorisi ve BEM yakınsaması

Basitleştirilmiş aktüatör disk momentum eşitlikleri:

\[
dT=4\pi\rho_{\mathrm{air}}rV^2a(1-a)F\,dr
\]

\[
dQ=4\pi\rho_{\mathrm{air}}r^3\Omega V a'(1-a)F\,dr
\]

\(F\), Prandtl uç/kök kaybı gibi düzeltmeleri temsil eder. BEM'de kanat elemanı kuvvetleri ile momentum eşitlikleri iteratif olarak uzlaştırılır. Tam çözücü için ayrıca:
- Prandtl uç ve kök kaybı,
- yüksek indüksiyon için Glauert/Buhl türü düzeltme,
- polar interpolasyonu ve geçerli aralık kontrolü,
- gerektiğinde dinamik stall, yaw, rüzgâr kesmesi ve dinamik inflow
gerekir. Yukarıdaki eşitlikler tek başına tam BEM çözücüsü değildir.

## 4. Türbin performans katsayıları

### 4.1. Güç katsayısı

\[
C_p=\frac{P_{\mathrm{aero}}}{\frac12\rho_{\mathrm{air}}\pi R^2V^3}
\]

Betz aktüatör disk üst sınırı:

\[
C_{p,\max}=\frac{16}{27}\approx0.593
\]

Bu ideal tek boyutlu aktüatör disk sınırıdır; gerçek türbinin garanti edilen performansı değildir.

### 4.2. İtki katsayısı

\[
C_T=\frac{T_{\mathrm{thrust}}}{\frac12\rho_{\mathrm{air}}\pi R^2V^2}
\]

## 5. MPPT ve Optimal Torque Control

Optimum uç hız oranı:

\[
\lambda_{\mathrm{opt}}=\frac{\Omega_{\mathrm{opt}}R}{V}
\]

\[
\Omega_{\mathrm{opt}}=\frac{\lambda_{\mathrm{opt}}V}{R}
\]

Sabit hava yoğunluğu, rotor geometrisi ve optimum \(C_p,\lambda\) yaklaşımında:

\[
K_{\mathrm{opt}}=
\frac12\frac{\rho_{\mathrm{air}}\pi R^5 C_{p,\mathrm{opt}}}{\lambda_{\mathrm{opt}}^3}
\]

\[
P_{\mathrm{opt}}=K_{\mathrm{opt}}\Omega^3
\]

\[
T_{\mathrm{turbine}}^*=K_{\mathrm{opt}}\Omega^2
\]

Bu Optimal Torque Control (OTC) ilişkisidir. MPPT, nominal altı çalışma bölgesinde jeneratörün elektromanyetik karşı torkunu güç elektroniği üzerinden değiştirerek rotorun optimum çalışma noktasını takip eder. MPPT mıknatıs yönünü çevirmez ve enerji yaratmaz.

Nominal güç bölgesinde pitch/güç sınırlaması; cut-in altında durma; cut-out üstünde güvenli durdurma uygulanır.

## 6. Eş eksenli manyetik dişli

### 6.1. Topoloji ve kutup ilişkisi

Klasik sabit modülatörlü harmonik eş eksenli topolojide seçilen çalışma harmoniki için:

\[
p_i+p_o=Q
\]

\(p_i,p_o\) iç/dış rotor kutup çifti sayıları; \(Q\) modülatör ferromanyetik kutup parçalarının sayısıdır. Bu ilişki kullanılan topoloji ve harmonik konvansiyonu için kaynak/analizle doğrulanmalıdır.

Sabit modülatör ve belirtilen konvansiyonda:

\[
p_i\theta_i+p_o\theta_o=C
\]

\[
p_i\omega_i+p_o\omega_o=0
\]

Dış rotor giriş, iç rotor çıkış ve \(p_o>p_i\) ise:

\[
G=\left|\frac{\omega_i}{\omega_o}\right|=\frac{p_o}{p_i}
\]

İşaretli hız oranı \(\omega_i/\omega_o=-G\) olur. Başka CMG topolojilerine bu bağıntı otomatik uygulanamaz. Hareketli modülatör varsa farklı kinematik ilişki gerekir.

Depodaki iki ayrı referans aday karıştırılmamalıdır:
- \(p_i=2,p_o=5,Q=7\), ideal iç/dış hız oranı \(-5/2\).
- \(p_i=3,p_o=14,Q=17\), ideal iç/dış hız oranı \(-14/3\).

Bunlardan biri nihai tasarım olarak seçilmemiştir.

### 6.2. Güç ve tork aktarımı

\[
P=T\omega
\]

\[
P_{\mathrm{out}}=\eta_{\mathrm{mag}}P_{\mathrm{in}}
\]

Dış rotor giriş, iç rotor çıkış ve hız büyüklüğü oranı \(G\) ise:

\[
T_{\mathrm{out}}=\frac{\eta_{\mathrm{mag}}T_{\mathrm{in}}}{G}
\]

Verim çalışma hızı, tork, sıcaklık ve kayıp bileşenlerine bağlıdır; sabit kabul edilmesi ancak açıkça tanımlı örnek hesapta mümkündür.

### 6.3. Maxwell denklemleri

Manyetostatik/makroskopik çerçevede:

\[
\nabla\cdot B=0
\]

\[
\nabla\times H=J_{\mathrm{free}}
\]

\[
B=\mu_0(H+M)
\]

Malzeme için gerekli constitutive law ayrıca belirtilmelidir. Ferromanyetik çelikte doğrusal olmayan B-H eğrisi doygunluğu temsil etmek için gerekebilir.

### 6.4. Maxwell gerilme tensörü ve tork

Manyetik olmayan hava bölgesinde:

\[
T_{ij}=\frac{1}{\mu_0}\left(B_iB_j-\frac12 B^2\delta_{ij}\right)
\]

\[
F=\oint_S \mathbf{T}\cdot\mathbf{n}\,dS
\]

\[
\boldsymbol{\tau}=\oint_S \mathbf{r}\times(\mathbf{T}\cdot\mathbf{n})\,dS
\]

Gerilme yüzeyi hava aralığında kalmalıdır. Maxwell gerilme sonucu ağ ve kontur değişimine karşı test edilmelidir; sanal iş/co-energy gibi bağımsız yöntemle kıyas tercih edilir.

Basitleştirilmiş birinci harmonik tork-açı yaklaşımı:

\[
T(\delta_e)\approx T_{\max}\sin(\delta_e)
\]

Bu, idealize edilmiş harmonik modeldir; gerçek tork haritası ve çekilme torku alan çözümünden çıkarılmalıdır.

### 6.5. Jeneratör tarafı hedef torku

\(G=\omega_g/\Omega\), sabit hız oranı ve yaklaşık sabit manyetik dişli verimi varsayımında:

\[
T_g^*=\frac{\eta_{\mathrm{mag}}K_{\mathrm{opt}}}{G^3}\omega_g^2
\]

Bu OTC hedefinin dişli oranından jeneratör tarafına aktarılmış ifadesidir. Gerçek denetleyicide verim haritası, dinamikler, kayıplar ve sınırlar hesaba katılmalıdır.

## 7. Aktif manyetik uyartım - isteğe bağlı araştırma kolu

Yardımcı sargı akımıyla etkin akı/tork kapasitesini ayarlama olasılığı araştırılabilir. Kavramsal gösterim:

\[
B_{\mathrm{eff}}\sim B_{\mathrm{PM}}+B_{\mathrm{aux}}(i_f)
\]

Bu yalnızca sezgisel bir yaklaşık gösterimdir. Doygunluk, kaçak akı, faz ve harmonikler nedeniyle gerçek alan ilişkisi doğrusal olmak zorunda değildir.

Aktif sargılar:
- bakır kaybı ve ısınma,
- güç elektroniği,
- kontrol karmaşıklığı,
- ek hacim/kütle
oluşturur. Pasif PM-CMG'ye karşı aynı koşullarda net enerji avantajı gösterilmeden aktif çözüm üstün ilan edilmez.

MPPT ile aktif uyartım aynı kontrol değildir: MPPT türbin çalışma noktasını ayarlar; aktif uyartım manyetik dişlinin etkin alan/tork kapasitesini etkiler.

## 8. Mekanik ve elektromechanik dinamik

Türbin tarafı için basitleştirilmiş rotor denklemi:

\[
J_r\frac{d\Omega}{dt}=T_{\mathrm{aero}}-T_{\mathrm{CMG,in}}-T_{\mathrm{loss,r}}
\]

Jeneratör tarafı:

\[
J_g\frac{d\omega_g}{dt}=T_{\mathrm{CMG,out}}-T_{\mathrm{gen}}-T_{\mathrm{loss,g}}
\]

Daha kapsamlı modelde dişli iç dinamikleri, mil burulması, yatak sürtünmesi, esneklik, tork dalgalanması ve senkronizasyon kaybı eklenir.

İdeal sabit hızlı ve kayıpsız gear örneğinde işaretli mekanik güç toplamı kapanmalıdır. Hareketli modülatör veya elastik enerji depolaması varsa enerji bilançosu buna göre genişletilir.

## 9. PMSG ve güç elektroniği

PMSG'nin mekanik giriş gücü:

\[
P_{\mathrm{mech,g}}=T_g\omega_g
\]

Elektriksel çıkış:

\[
P_{\mathrm{el}}=\eta_g P_{\mathrm{mech,g}}
\]

\(\eta_g\), hız/tork/sıcaklık/yük haritasından alınmalıdır. Doğrultucu, DC-link, DC-DC ve inverter için ayrı kayıp modelleri gerekir.

Yüzey mıknatıslı PMSG için uygun dq konvansiyonunda, \(L_d\approx L_q\) ve \(i_d\approx0\) sadeleştirmesiyle:

\[
T_e\approx \frac32 p_g\psi_f i_q
\]

Burada \(p_g\) jeneratör kutup çifti sayısı, \(\psi_f\) mıknatıs akı bağlantısı, \(i_q\) q-ekseni akımıdır. Bu ilişki rotor/sargı topolojisi ve Park dönüşüm konvansiyonu ile doğrulanmalıdır; tüm PMSG tiplerine otomatik uygulanmaz.

## 10. Kayıp, termal ve yapısal modeller

### 10.1. Bütün sistem net güç

Bileşen verimleri ardışık ve çakışmayan sistem sınırlarıyla tanımlanırsa:

\[
P_{\mathrm{net}}=
P_{\mathrm{aero}}\eta_{\mathrm{mech}}\eta_{\mathrm{mag}}\eta_{\mathrm{gen}}\eta_{\mathrm{conv}}-P_{\mathrm{aux}}
\]

Aynı kayıp birden çok verim katsayısına dahil edilmemelidir. Daha iyi yaklaşım, her bileşen için ayrı kayıp haritası ve açık güç bilançosudur.

### 10.2. Basitleştirilmiş termal denge

\[
mc_p\frac{dT}{dt}
=P_{\mathrm{loss}}-hA_s(T-T_\infty)-\varepsilon\sigma_{\mathrm{SB}}A_s(T^4-T_\infty^4)
\]

Bu toplulaştırılmış bir yaklaşık modeldir. Nihai sistemde katı içi ısı iletimi, temas ısıl direnci, bileşen bazlı ısı üretimi ve gerçek sınır koşulları gerekebilir.

### 10.3. Türbülans ve yorulma

\[
TI=\frac{\sigma_V}{\overline V}
\]

Miner doğrusal birikimli hasar yaklaşımı:

\[
D=\sum_j\frac{n_j}{N_j}
\]

S-N eğrileri, yük spektrumu, ortalama gerilme ve uygun malzeme verisi olmadan yorulma ömrü sonucu verilmez.

## 11. Yıllık enerji ve rüzgâr dağılımı

Gerçek zaman serisiyle:

\[
E_{\mathrm{annual}}=\int_0^{8760h}P_{\mathrm{net}}(t)\,dt
\]

Ayrık zaman serisiyle:

\[
E_{\mathrm{annual}}\approx\sum_k P_{\mathrm{net}}(V_k)\Delta t_k
\]

Weibull hız dağılımı kullanılacaksa:

\[
f(V)=\frac{k}{c}\left(\frac{V}{c}\right)^{k-1}\exp[-(V/c)^k]
\]

\[
E_{\mathrm{annual}}=8760\int_0^\infty P_{\mathrm{net}}(V)f(V)\,dV
\]

Weibull, saha verisine uyumu gösterildiğinde kullanılmalıdır. Saatlik/alt-saatlik gerçek zaman serisi genellikle tercih edilir. \(\mathbb{E}[V^3]\neq\mathbb{E}[V]^3\); ortalama hızın küpüyle yıllık enerji hesaplanmaz.

## 12. Optimizasyon problemi

Tasarım değişkenleri:
- HAWT: \(R\), kanat sayısı, kord/burulma profili, profil seçimi, pitch sınırları.
- CMG: \(p_i,p_o,Q\), mıknatıs boyutları/açıları, hava aralıkları, modülatör, segmentasyon, aktif uzunluk ve dişli oranı.
- Jeneratör: kutup sayısı, sargı, nominal devir/tork/güç.
- Malzeme: mıknatıs/çelik özellikleri ve sıcaklık bağımlılığı.

Kontrol değişkenleri:
- Pitch \(\beta\), rotor ve jeneratör hızı, jeneratör tork/akım komutu, MPPT ve opsiyonel aktif uyartım akımı.

Ana hedef:

\[
\max_{\mathbf{x},\mathbf{u}} E_{\mathrm{net,annual}}
\]

Yan kısıtlar: tork kapasitesi, tork dalgalanması, sıcaklık, demanyetizasyon, yapısal gerilme, titreşim, nominal güç/hız, güvenlik, üretilebilirlik, kütle/hacim ve maliyet.

Tek bir ağırlıklı skor yerine Pareto çözümleri ve her metriğin ayrı değeri raporlanmalıdır. Optimizasyon algoritması küresel optimum garantisi vermiyorsa sonuç yerel/sezgisel aday olarak adlandırılmalıdır.

## 13. Belirsizlik yayılımı

Girdi vektörü \(x\), çıktı \(y=f(x)\) için doğrusal yaklaşım:

\[
\Sigma_y\approx J_f\Sigma_xJ_f^\mathsf{T}
\]

Burada \(J_f\) duyarlılık Jacobian'ı, \(\Sigma_x\) girdi kovaryansıdır. Kuvvetli doğrusal olmayanlıkta veya çok modlu dağılımda seeded Monte Carlo/başka yöntem kullanılabilir. Dağılımlar ölçülmemişse sonuçlar varsayıma koşulludur; güvenilirlik olasılığı gibi sunulamaz.

## 14. Kontrol mimarisi

Otonom MPPT döngüsü:
1. Sensör rüzgâr, hız, tork, akım, gerilim ve sıcaklık ölçer.
2. Kontrolcü optimum \(\lambda\), hız ve hedef torku hesaplar.
3. Jeneratör güç elektroniği q-ekseni akımını/elektromanyetik karşı torku düzenler.
4. Rotor yeni çalışma noktasına yaklaşır.
5. Döngü yenilenir.

Bu algoritmik/kapalı çevrim otonomidir; öğrenen yapay zekâ olduğu iddia edilmez. Koruma katmanı aşırı hız, aşırı tork, sıcaklık, titreşim, DC bara ve senkronizasyon sınırlarını gözetmelidir.

## 15. Formül kabul kaydı

Her uygulanan denklem için zorunlu kayıt:
1. Fiziksel anlamı.
2. SI birimleri.
3. Koordinat ve işaret konvansiyonu.
4. Varsayımlar.
5. Geçerlilik alanı ve ihmal edilen etkiler.
6. Sayısal test/benchmark.
7. Bağımsız doğrulama yöntemi.
8. Kod revizyonu, girdi ve çıktı hash'leri.

## 16. Referanslar ve proje içi kaynaklar

- NREL, AeroDyn v15 User’s Guide: https://www.nrel.gov/wind/nwtc/assets/pdfs/aerodyn-manual.pdf
- NREL, Aerodynamic Theory Manual: https://www2.nrel.gov/docs/libraries/wind-docs/ad-theory.pdf
- IEC 60404-8-1:2023, permanent magnet materials: https://webstore.iec.ch/en/publication/68440
- Coaxial magnetic gear pole-pair selection study, IEEE JESTPE: https://ieeexplore.ieee.org/abstract/document/9333625/
- Wind energy conversion and MPPT/control review: https://www.mdpi.com/1996-1073/15/18/6694
- Repository CMG benchmark protocol: CMG_PHASE0_2_UNIFIED_VERIFICATION_PROTOCOL.md
- Repository 3D transient model specification: 3D_TRANSIENT_MODEL_SPEC.md
- Repository field/optimization evidence boundaries: PROJECT_STATE.md, OPTIMIZATION_ROBUSTNESS.md, VIRTUAL_LAB_ARCHITECTURE.md
