# BAB I PENDAHULUAN

## 1.1 Latar Belakang

Sisa makanan merupakan jenis sampah yang paling banyak dihasilkan di Indonesia. Berdasarkan data Sistem Informasi Pengelolaan Sampah Nasional (SIPSN) Kementerian Lingkungan Hidup, sisa makanan menyumbang 39,87% dari total timbulan sampah nasional pada tahun 2024, atau hampir 20 juta ton (Kompas, 2024). Proporsi ini konsisten menempati urutan pertama sejak 2018 dan kembali meningkat menjadi sekitar 40,76% pada 2025 (GoodStats, 2025).

Dampak ekonominya juga besar. Kajian *Food Loss and Waste* yang dilakukan Kementerian PPN/Bappenas memperkirakan bahwa pada periode 2000–2019 Indonesia membuang 23–48 juta ton pangan per tahun, atau 115–184 kg per kapita per tahun. Kerugian ekonomi yang ditimbulkan mencapai Rp213–551 triliun per tahun, setara 4–5% Produk Domestik Bruto, dan jumlah pangan yang terbuang tersebut setara dengan kebutuhan energi 61–125 juta orang (Bappenas, 2021). Pemerintah kemudian memasukkan pengurangan *food loss and waste* ke dalam RPJMN 2025–2029 dengan target pengurangan 3–5% per tahun (Investortrust, 2026).

Kajian Bappenas yang sama menunjukkan bahwa timbulan terbesar terjadi pada tahap konsumsi, dan sekitar 80% sampah makanan pada tahap tersebut berasal dari rumah tangga (Mongabay, 2021). Penyebab utamanya adalah pola konsumsi rumah tangga, mulai dari perencanaan, pembelian, pengolahan, hingga konsumsi (Bappenas, 2021). Survei GoodStats terhadap 1.000 responden pada 2024 menemukan bahwa 47% responden membuang makanan karena sudah tidak segar (GoodStats, 2024). Riset GRASP 2030 di Jakarta juga mencatat bahwa banyak rumah tangga lupa akan stok bahan, tidak sempat mengolahnya, atau menyimpannya terlalu lama, sehingga sisa pangan lebih banyak dipicu oleh kegagalan pengelolaan daripada keterbatasan ketersediaan bahan (Kompas, 2026).

Salah satu bentuk kegagalan pengelolaan tersebut adalah ketidaktahuan dalam mengolah bahan yang tersedia. Studi nasional Fight Food Waste CRC di Australia terhadap 2.885 pengambil keputusan rumah tangga menemukan bahwa kurangnya pengetahuan tentang memasak, cara mengolah ulang bahan, dan cara menghabiskan sisa bahan termasuk faktor utama penyebab sampah makanan rumah tangga (SBS, 2021). Riset observasi *Kitchen Life 2* oleh Food Standards Agency di Inggris juga mengidentifikasi kurangnya keterampilan merencanakan menu sebagai pemicu terbuangnya makanan (Food Standards Agency, 2023). Fenomena ini dikenal dengan istilah *fridge blindness*, yaitu kondisi ketika seseorang memiliki bahan makanan tetapi tidak terpikir akan dimasak menjadi apa (Green Queen, 2024).

Pendekatan yang telah diteliti untuk mengatasi masalah tersebut adalah sistem rekomendasi resep berbasis bahan yang tersedia. RecipeIS (2023) mengembangkan sistem rekomendasi resep dengan premis bahwa salah satu cara mengurangi sampah makanan adalah memanfaatkan bahan yang sudah ada di rumah. Penelitian lain mengusulkan rekomendasi resep sosial yang dirancang khusus untuk mengurangi sampah makanan rumah tangga (CHI, 2014). Di Indonesia, pendekatan serupa telah diterapkan menggunakan *content-based filtering* dengan Word2Vec untuk merekomendasikan resep dari sisa bahan di dapur (Telkom University, t.t.).

Meski demikian, sistem rekomendasi tersebut umumnya hanya menampilkan daftar resep tanpa dapat menjawab pertanyaan lanjutan dari pengguna, misalnya bahan pengganti ketika suatu bahan tidak tersedia atau penjelasan langkah memasak tertentu. Platform resep populer seperti Cookpad juga lebih mengandalkan pencarian berdasarkan nama masakan, sehingga pengguna perlu terlebih dahulu tahu apa yang ingin dimasak. Perkembangan *Natural Language Processing* (NLP), khususnya pendekatan *Retrieval-Augmented Generation* (RAG), memungkinkan pembangunan sistem tanya jawab yang dapat memahami masukan bahasa sehari-hari, menemukan resep yang relevan dari basis data, lalu menyusun jawaban secara percakapan.

Ketersediaan data resep berbahasa Indonesia mendukung pengembangan sistem tersebut. Dataset *Indonesian Food Recipes* berisi sekitar 14.000 resep dari Cookpad yang mencakup judul, daftar bahan, langkah memasak, dan jumlah apresiasi pengguna, dengan bahan utama ayam, sapi, kambing, telur, tahu, tempe, dan ikan (Kaggle, 2018). Namun, data tersebut memiliki format bahan yang tidak seragam, sehingga diperlukan tahap pemrosesan teks sebelum dapat dimanfaatkan.

Berdasarkan uraian tersebut, penelitian ini membangun chatbot *question answering* berbahasa Indonesia yang membantu pengguna menemukan resep berdasarkan bahan yang mereka miliki serta menjawab pertanyaan lanjutan seputar resep tersebut. Sistem ini diharapkan dapat membantu rumah tangga memanfaatkan bahan makanan yang tersedia sebelum terbuang.

## 1.2 Rumusan Masalah

1. Bagaimana membangun chatbot berbasis *Retrieval-Augmented Generation* (RAG) yang dapat merekomendasikan resep masakan Indonesia berdasarkan bahan yang dimiliki pengguna?
2. Bagaimana pengaruh normalisasi nama bahan terhadap ketepatan pencarian resep, mengingat data resep memiliki penulisan bahan yang tidak seragam?
3. Metode *retrieval* mana yang memberikan hasil terbaik dalam menemukan resep yang relevan, antara TF-IDF, BM25, dan *dense embedding*?

## 1.3 Tujuan

1. Membangun chatbot berbasis RAG yang dapat merekomendasikan resep masakan Indonesia dari bahan yang dimiliki pengguna dan menjawab pertanyaan lanjutan seputar resep tersebut.
2. Mengukur pengaruh normalisasi nama bahan terhadap ketepatan pencarian resep.
3. Membandingkan kinerja metode *retrieval* TF-IDF, BM25, dan *dense embedding* menggunakan metrik Recall@k dan *Mean Reciprocal Rank* (MRR).

## 1.4 Batasan Masalah

1. Data resep yang digunakan adalah dataset *Indonesian Food Recipes* dari Cookpad (diambil tahun 2018) melalui versi HuggingFace `Sultannn/id_recipe`, sebanyak 14.942 resep setelah pembersihan.
2. Resep terbatas pada masakan dengan bahan utama ayam, sapi, kambing, telur, tahu, tempe, dan ikan/seafood sesuai cakupan dataset.
3. Sistem hanya menerima masukan dan memberikan jawaban dalam bahasa Indonesia berbentuk teks.
4. Sistem ditujukan untuk bahan mentah yang belum diolah, bukan sisa makanan matang.
5. Sistem tidak memberikan informasi gizi atau saran kesehatan.
6. Jawaban atas pertanyaan di luar isi dataset, seperti bahan pengganti, berasal dari pengetahuan model bahasa dan tidak dijamin kebenarannya.
7. Sistem tidak mengukur dampak langsung terhadap pengurangan jumlah sampah makanan. Evaluasi difokuskan pada ketepatan rekomendasi resep.

---

## Daftar Pustaka

> Catatan: entri bertanda **[lengkapi]** masih perlu dilengkapi nama penulis atau tanggal aksesnya dari sumber aslinya. Sesuaikan format dengan gaya sitasi yang diminta dosen (APA, IEEE, dll.).

1. Bappenas. (2021). *Ringkasan Eksekutif: Kajian Food Loss and Waste di Indonesia dalam Rangka Mendukung Penerapan Ekonomi Sirkular dan Pembangunan Rendah Karbon*. Kementerian PPN/Bappenas & Waste4Change. https://lcdi-indonesia.id/wp-content/uploads/2021/06/Executive-Summary-FLW-VER1-FINAL-REV2.pdf
2. CHI. (2014). *Social Recipe Recommendation to Reduce Food Waste*. Proceedings of CHI '14 Extended Abstracts. **[lengkapi nama penulis]** https://www.aminer.org/pub/53e9a922b7602d9703276684/social-recipe-recommendation-to-reduce-food-waste
3. Food Standards Agency. (2023). *Kitchen Life 2: Creating Food Waste*. **[lengkapi tahun terbit dari dokumen]** https://www.food.gov.uk/sites/default/files/media/document/Creating%20food%20waste.pdf
4. GoodStats. (2024). *Porsi Berlebih hingga Tidak Segar: Alasan Pembuangan Sisa Makanan 2024*. https://data.goodstats.id/statistic/porsi-berlebih-hingga-tidak-segar-alasan-pembuangan-sisa-makanan-2024-i139M
5. GoodStats. (2025). *Sampah Indonesia Didominasi Sisa Makanan pada 2025*. https://goodstats.id/article/sampah-indonesia-didominasi-sisa-makanan-pada-2025-Yttj3
6. Green Queen. (2024). *Meal Reveal: Hellmann's Launches AI Recipe Tool to Cut Household Food Waste*. **[lengkapi tahun]** https://www.greenqueen.com.hk/meal-reveal-hellmanns-google-cloud-ai-recipe-household-food-waste/
7. Investortrust. (2026). *Pangan Terbuang RI Capai 48 Juta Ton, Kerugian Rp 551 Triliun*. https://investortrust.id/esg/118768/pangan-terbuang-ri-capai-48-juta-ton-kerugian-rp-551-triliun
8. Kaggle. (2018). *Indonesian Food Recipes* (canggih). Data diambil dari Cookpad pada 23 Februari 2018. https://www.kaggle.com/datasets/canggih/indonesian-food-recipes
9. Kompas. (2024, 28 Juli). *11,3 Juta Ton Sampah Indonesia Tidak Terkelola dengan Baik*. https://lestari.kompas.com/read/2024/07/28/130000286/11-3-juta-ton-sampah-indonesia-tidak-terkelola-dengan-baik
10. Kompas. (2026, 25 September). *Dilema Rumit di Balik Sisa Makanan Berkuah*. https://lestari.kompas.com/read/2026/09/25/175805686/dilema-rumit-di-balik-sisa-makanan-berkuah
11. Mongabay Indonesia. (2021, 17 Oktober). *Mubazir Makanan Buruk bagi Iklim*. https://mongabay.co.id/2021/10/17/mubazir-makanan-buruk-bagi-iklim/
12. RecipeIS. (2023). RecipeIS—Recipe Recommendation System Based on Recognition of Food Ingredients. *Applied Sciences, 13*(13), 7880. https://doi.org/10.3390/app13137880 **[lengkapi nama penulis]**
13. SBS. (2021, 7 Juli). *$965 a Year Straight in the Bin? Our Grandparents Could Be the Answer*. (Melaporkan studi Fight Food Waste CRC.) https://www.sbs.com.au/food/article/2021/07/07/965-year-straight-bin-our-grandparents-could-be-answer
14. Telkom University. (t.t.). *Sistem Rekomendasi Resep Masakan Berdasarkan Sisa Bahan Makanan di Dapur Menggunakan Content Based Filtering dengan Metode Word2Vec*. **[lengkapi nama penulis dan tahun]** https://repositori.telkomuniversity.ac.id/pustaka/files/242564/abstract/sistem-rekomendasi-resep-masakan-berdasarkan-sisa-bahan-makanan-di-dapur-menggunakan-content-based-filtering-dengan-metode-word2vec-dalam-bentuk-buku-karya-ilmiah.pdf
