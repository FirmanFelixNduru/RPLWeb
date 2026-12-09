"""
CompareBuy — Curated Product Database
~20 products across 5 categories with realistic Indonesian market data.
"""
from app.schemas import (
    Product, ProductSpecs, ReviewSentiment, WarrantyInfo, ProductCategory
)
from app.data.catalog_loader import load_catalog_batches

PRODUCTS: list[Product] = [
    # ═══════════════════════════════════════════
    # SMARTPHONES
    # ═══════════════════════════════════════════
    Product(
        id="sm-001",
        name="Samsung Galaxy S24 Ultra",
        brand="Samsung",
        category=ProductCategory.SMARTPHONE,
        price=21999000,
        image="https://images.unsplash.com/photo-1610945265064-0e34e5519bbf?w=600&auto=format&fit=crop&q=80",
        description="Flagship Samsung dengan S Pen, kamera 200MP, dan layar Dynamic AMOLED 2X terbaik di kelasnya.",
        specs=ProductSpecs(
            display="6.8\" Dynamic AMOLED 2X, 3120x1440",
            processor="Snapdragon 8 Gen 3",
            gpu="Adreno 750 (1 GHz)",
            ram="12 GB",
            storage="256 GB / 512 GB / 1 TB",
            battery="5000 mAh",
            charging="45W Fast Charging (PD 3.0), 15W Fast Wireless, 4.5W Reverse Wireless",
            ports="USB Type-C 3.2 Gen 1, OTG, DisplayPort via Type-C",
            camera="200MP + 50MP + 12MP + 10MP",
            os="Android 14 (One UI 6.1)",
            weight="232g",
            connectivity="5G, Wi-Fi 7, Bluetooth 5.3, UWB",
            refresh_rate="1-120Hz Adaptive",
            resolution="3120 x 1440 (QHD+)",
            water_resistance="IP68",
            build_material="Titanium Frame, Gorilla Armor",
            special_features="S Pen, Galaxy AI, Nightography",
            base_configuration="12 GB RAM / 256 GB UFS 4.0",
            variants_note="Tersedia varian 12 GB / 512 GB (Rp23.999.000) dan 12 GB / 1 TB (Rp27.999.000) resmi Samsung Newsroom ID."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.6,
            total_reviews=12840,
            pros=["Kamera zoom 100x luar biasa", "S Pen sangat produktif", "Layar super tajam & terang", "Galaxy AI berguna di keseharian", "Baterai tahan seharian penuh"],
            cons=["Berat dan besar", "Harga sangat premium", "Pengisian daya relatif lambat (45W)"],
            summary="Smartphone Android terlengkap untuk power users yang butuh produktivitas dan kamera terbaik."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Garansi resmi Samsung Electronics Indonesia (SEIN) 1 tahun perlindungan hardware dan software manufaktur. Baterai bawaan 12 bulan. Kerusakan akibat cairan atau fisik tidak ditanggung.",
            claim_ease=8,
            official_service_centers=350,
            score=82.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Produsen (SEIN)',
            battery_warranty_months=12,
            charger_warranty_months=None,
            service_type='Carry-in',
            warranty_source_url='https://www.samsung.com/id/support/warranty/',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=samsung+galaxy+s24+ultra",
            "shopee": "https://shopee.co.id/search?keyword=samsung+galaxy+s24+ultra",
            "lazada": "https://www.lazada.co.id/catalog/?q=samsung+galaxy+s24+ultra"
        },
        tags=["flagship", "s-pen", "200mp", "ai", "titanium", "5g"],
        release_year=2024,
        score_performance=95,
        score_camera=98,
        score_battery=80,
        score_display=97,
        score_build_quality=95,
        score_value=60,
        score_audio=82,
        score_software=88
    ),
    Product(
        id="sm-002",
        name="iPhone 15 Pro Max",
        brand="Apple",
        category=ProductCategory.SMARTPHONE,
        price=24999000,
        image="https://images.unsplash.com/photo-1695048133142-1a20484d2569?w=600&auto=format&fit=crop&q=80",
        description="iPhone termahal dengan chip A17 Pro, kamera periscope 5x, dan body titanium premium.",
        specs=ProductSpecs(
            display="6.7\" Super Retina XDR OLED, 2796x1290",
            processor="A17 Pro (3nm)",
            gpu="Apple A17 Pro GPU 6-core (Hardware Ray Tracing)",
            ram="8 GB",
            storage="256 GB / 512 GB / 1 TB",
            battery="4441 mAh",
            charging="27W Fast Charging USB-C (50% dlm 30 menit), 15W MagSafe Wireless, 4.5W Reverse Wired",
            ports="USB Type-C 3.2 Gen 2 (hingga 10Gbps), DisplayPort",
            camera="48MP + 12MP + 12MP (Periscope 5x)",
            os="iOS 17",
            weight="221g",
            connectivity="5G, Wi-Fi 6E, Bluetooth 5.3, UWB",
            refresh_rate="1-120Hz ProMotion",
            resolution="2796 x 1290",
            water_resistance="IP68",
            build_material="Titanium Frame, Ceramic Shield",
            special_features="Action Button, USB-C, ProRes Video",
            base_configuration="8 GB RAM / 256 GB Penyimpanan Flash Internal",
            variants_note="Varian 512 GB dan 1 TB tersedia di jaringan distributor ritel; harga alternatif saat ini belum terverifikasi per SKU."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.7,
            total_reviews=18920,
            pros=["Performa chip A17 Pro tak tertandingi", "Ekosistem Apple seamless", "Video recording terbaik di smartphone", "Build quality premium titanium", "Software update 5+ tahun"],
            cons=["Harga paling mahal", "Customization terbatas", "Charger dan aksesoris terpisah"],
            summary="Pilihan terbaik untuk pengguna ekosistem Apple yang butuh performa dan kamera video terbaik."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Garansi terbatas Apple 1 tahun di Apple Authorised Service Provider (AASP: iBox, Digimap, Mitracare). Baterai bawaan terlindungi 12 bulan. Dapat diperpanjang via AppleCare+.",
            claim_ease=9,
            official_service_centers=45,
            score=88.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Distributor / Authorized Reseller',
            battery_warranty_months=12,
            charger_warranty_months=None,
            service_type='Carry-in',
            warranty_source_url='https://www.apple.com/id/legal/warranty/products/ios-warranty-rest-of-apac-indonesian.html',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=iphone+15+pro+max",
            "shopee": "https://shopee.co.id/search?keyword=iphone+15+pro+max",
            "lazada": "https://www.lazada.co.id/catalog/?q=iphone+15+pro+max"
        },
        tags=["flagship", "titanium", "a17-pro", "5g", "ios", "periscope"],
        release_year=2023,
        score_performance=97,
        score_camera=94,
        score_battery=78,
        score_display=95,
        score_build_quality=96,
        score_value=55,
        score_audio=85,
        score_software=95
    ),
    Product(
        id="sm-003",
        name="Google Pixel 8 Pro",
        brand="Google",
        category=ProductCategory.SMARTPHONE,
        price=14999000,
        image="https://images.unsplash.com/photo-1598327105666-5b89351aff97?w=600&auto=format&fit=crop&q=80",
        description="Smartphone AI-first dari Google dengan kamera komputasional terbaik dan 7 tahun update.",
        specs=ProductSpecs(
            display="6.7\" LTPO OLED, 2992x1344",
            processor="Google Tensor G3",
            gpu="Immortalis-G715s MC10",
            ram="12 GB",
            storage="128 GB / 256 GB / 512 GB",
            battery="5050 mAh",
            charging="30W Fast Charging (PD 3.0 PPS), 23W Fast Wireless (Pixel Stand), Battery Share",
            ports="USB Type-C 3.2 Gen 2",
            camera="50MP + 48MP + 48MP",
            os="Android 14 (Stock)",
            weight="213g",
            connectivity="5G, Wi-Fi 7, Bluetooth 5.3",
            refresh_rate="1-120Hz LTPO",
            resolution="2992 x 1344",
            water_resistance="IP68",
            build_material="Aluminum Frame, Gorilla Glass Victus 2",
            special_features="Magic Eraser, Best Take, Audio Magic Eraser, 7yr updates",
            base_configuration="12 GB RAM / 128 GB UFS 3.1",
            variants_note="Varian 256 GB dan 512 GB belum terverifikasi harga resminya (pasar impor non-ATPM)."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.4,
            total_reviews=6730,
            pros=["AI photo editing terbaik", "Stock Android paling bersih", "7 tahun update OS & security", "Night mode kamera luar biasa"],
            cons=["Tensor G3 kurang kencang untuk gaming", "Service center terbatas di Indonesia", "Kadang overheat saat multitask berat"],
            summary="Smartphone terbaik untuk pecinta fotografi komputasional dan pure Android experience."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Unit pasar impor (non-ATPM). Garansi resmi lokal produsen tidak berlaku di Indonesia. Durasi 12 bulan merupakan acuan katalog; klaim bergantung pada ketentuan penjual/toko marketplace dan IMEI terdaftar.",
            claim_ease=5,
            official_service_centers=10,
            score=58.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Pasar Impor / Toko Non-ATPM',
            battery_warranty_months=None,
            charger_warranty_months=None,
            service_type='Kirim ke Toko / Luar Negeri',
            warranty_source_url='https://support.google.com/pixelphone/answer/9218411',
            verification_status='Garansi distributor atau penjual tertentu'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=google+pixel+8+pro",
            "shopee": "https://shopee.co.id/search?keyword=google+pixel+8+pro",
            "lazada": "https://www.lazada.co.id/catalog/?q=google+pixel+8+pro"
        },
        tags=["ai-camera", "stock-android", "7yr-update", "5g", "flagship"],
        release_year=2023,
        score_performance=80,
        score_camera=96,
        score_battery=82,
        score_display=90,
        score_build_quality=82,
        score_value=75,
        score_audio=78,
        score_software=98
    ),
    Product(
        id="sm-004",
        name="Xiaomi 14 Ultra",
        brand="Xiaomi",
        category=ProductCategory.SMARTPHONE,
        price=14999000,
        image="https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=600&auto=format&fit=crop&q=80",
        description="Flagship Xiaomi kolaborasi Leica dengan kamera 1-inch sensor dan performa kelas atas.",
        specs=ProductSpecs(
            display="6.73\" LTPO AMOLED, 3200x1440",
            processor="Snapdragon 8 Gen 3",
            gpu="Adreno 750",
            ram="16 GB",
            storage="512 GB",
            battery="5000 mAh",
            charging="90W HyperCharge Kabel, 80W Wireless HyperCharge, 10W Reverse Wireless",
            ports="USB Type-C 3.2 Gen 2, DisplayPort",
            camera="50MP (1-inch Sony LYT-900) + 50MP + 50MP",
            os="Android 14 (HyperOS)",
            weight="227g",
            connectivity="5G, Wi-Fi 7, Bluetooth 5.4",
            refresh_rate="1-120Hz LTPO",
            resolution="3200 x 1440 (QHD+)",
            water_resistance="IP68",
            build_material="Aluminum Frame, Eco Leather / Glass",
            special_features="Leica Optics, 1-inch Sensor, Photography Kit Support",
            base_configuration="16 GB LPDDR5X / 512 GB UFS 4.0",
            variants_note="Varian 1 TB belum terverifikasi harga resminya (pasar impor non-ATPM)."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.5,
            total_reviews=4280,
            pros=["Sensor kamera 1-inch terbaik untuk low-light", "Leica color science natural", "RAM 16GB multitask mulus", "Layar QHD+ sangat tajam"],
            cons=["HyperOS masih ada bug sesekali", "Photography kit aksesoris mahal", "Agak berat untuk ukurannya"],
            summary="Smartphone fotografer profesional dengan sensor kamera terbesar dan kolaborasi Leica."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Model tidak terdaftar dalam rilis resmi PT Xiaomi Technology Indonesia. Unit acuan merupakan pasar impor non-ATPM dengan garansi toko/penjual independen. Pusat servis resmi lokal tidak menjamin suku cadang resmi.",
            claim_ease=7,
            official_service_centers=280,
            score=74.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Pasar Impor / Toko Non-ATPM',
            battery_warranty_months=None,
            charger_warranty_months=None,
            service_type='Kirim ke Toko / Importir',
            warranty_source_url='https://www.mi.co.id/id/service/warranty/',
            verification_status='Garansi distributor atau penjual tertentu'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=xiaomi+14+ultra",
            "shopee": "https://shopee.co.id/search?keyword=xiaomi+14+ultra",
            "lazada": "https://www.lazada.co.id/catalog/?q=xiaomi+14+ultra"
        },
        tags=["leica", "1-inch-sensor", "flagship", "5g", "photography"],
        release_year=2024,
        score_performance=94,
        score_camera=97,
        score_battery=81,
        score_display=93,
        score_build_quality=88,
        score_value=72,
        score_audio=80,
        score_software=78
    ),
    Product(
        id="sm-005",
        name="POCO X6 Pro 5G",
        brand="POCO",
        category=ProductCategory.SMARTPHONE,
        price=4999000,
        image="https://images.unsplash.com/photo-1567581935884-3349723552ca?w=600&auto=format&fit=crop&q=80",
        description="Mid-range killer dengan Dimensity 8300 Ultra, layar AMOLED 120Hz, dan pengisian daya 67W.",
        specs=ProductSpecs(
            display="6.67\" Flow AMOLED, 2712x1220",
            processor="MediaTek Dimensity 8300 Ultra",
            gpu="Mali-G615-MC6",
            ram="8 GB / 12 GB",
            storage="256 GB / 512 GB",
            battery="5000 mAh",
            charging="67W Turbo Charging Kabel (Adaptor 67W disertakan)",
            ports="USB Type-C 2.0, OTG",
            camera="64MP + 8MP + 2MP",
            os="Android 14 (HyperOS)",
            weight="186g",
            connectivity="5G, Wi-Fi 6, Bluetooth 5.3",
            refresh_rate="120Hz",
            resolution="2712 x 1220 (1.5K)",
            water_resistance="IP54",
            build_material="Plastic Frame, Gorilla Glass Victus",
            special_features="67W Turbo Charging, LiquidCool 2.0",
            base_configuration="12 GB LPDDR5X / 512 GB UFS 4.0",
            variants_note="Varian tunggal resmi yang dirilis di Indonesia (12 GB RAM / 512 GB Storage)."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.3,
            total_reviews=8950,
            pros=["Performa gaming luar biasa di harganya", "Layar AMOLED 1.5K sangat tajam", "Charging 67W super cepat", "Harga sangat kompetitif"],
            cons=["Kamera ultrawide biasa saja", "Build plastik kurang premium", "Bloatware cukup banyak"],
            summary="Best value smartphone untuk gaming dan penggunaan sehari-hari di bawah 5 juta."
        ),
        warranty=WarrantyInfo(
            duration_months=15,
            coverage="Garansi resmi PT Xiaomi Technology Indonesia 15 bulan suku cadang dan perbaikan telepon genggam di Exclusive Service Center. Adaptor charger bawaan bergaransi 6 bulan. Durasi terpisah baterai tanam belum terverifikasi.",
            claim_ease=7,
            official_service_centers=280,
            score=74.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Produsen (PT Xiaomi Technology Indonesia)',
            battery_warranty_months=None,
            charger_warranty_months=6,
            service_type='Carry-in',
            warranty_source_url='https://www.mi.co.id/id/service/warranty/',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=poco+x6+pro",
            "shopee": "https://shopee.co.id/search?keyword=poco+x6+pro",
            "lazada": "https://www.lazada.co.id/catalog/?q=poco+x6+pro"
        },
        tags=["mid-range", "gaming", "5g", "value", "fast-charging"],
        release_year=2024,
        score_performance=82,
        score_camera=65,
        score_battery=85,
        score_display=84,
        score_build_quality=62,
        score_value=95,
        score_audio=68,
        score_software=70
    ),

    # ═══════════════════════════════════════════
    # LAPTOPS
    # ═══════════════════════════════════════════
    Product(
        id="lp-001",
        name="MacBook Air M3",
        brand="Apple",
        category=ProductCategory.LAPTOP,
        price=18999000,
        image="https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80",
        description="Laptop ultraportable Apple dengan chip M3, fanless design, dan baterai hingga 18 jam.",
        specs=ProductSpecs(
            display="13.6\" Liquid Retina, 2560x1664",
            processor="Apple M3 (8-core CPU, 10-core GPU)",
            gpu="Apple M3 GPU 10-core (Integrated)",
            ram="8 GB / 16 GB / 24 GB Unified Memory (LPDDR5-6400, 100 GB/s)",
            storage="256 GB / 512 GB / 1 TB / 2 TB SSD",
            battery="52.6 Wh (Up to 18 hours)",
            charging="Adaptor Daya 30W USB-C / 35W Dual USB-C / 70W Fast Charging",
            ports="2x Thunderbolt / USB 4, Port Pengisian MagSafe 3, Jack audio 3.5mm",
            camera="1080p FaceTime HD",
            os="macOS Sonoma",
            weight="1.24 kg",
            connectivity="Wi-Fi 6E, Bluetooth 5.3",
            screen_size="13.6 inch",
            resolution="2560 x 1664",
            build_material="100% Recycled Aluminum",
            special_features="MagSafe, Fanless Design, Spatial Audio",
            base_configuration="8 GB Unified Memory / 256 GB SSD",
            variants_note="Varian memori (16 GB / 24 GB) dan SSD (512 GB) tersedia di ritel resmi; harga resmi alternatif belum terverifikasi secara terpisah."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.7,
            total_reviews=15200,
            pros=["Baterai tahan 18 jam nyata", "Fanless — zero noise", "Performa M3 sangat kencang untuk daily use", "Build quality premium aluminum", "Layar Liquid Retina tajam"],
            cons=["RAM 8GB base kurang untuk heavy multitask", "Port terbatas (2x USB-C)", "Tidak bisa upgrade RAM/Storage"],
            summary="Laptop terbaik untuk mahasiswa dan profesional yang butuh portabilitas dan baterai tahan lama."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Garansi terbatas Apple 1 tahun internasional dan resmi Indonesia melalui jaringan AASP (iBox, Digimap, Mitracare). Baterai dan adaptor daya bawaan terlindungi 12 bulan.",
            claim_ease=9,
            official_service_centers=45,
            score=88.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Distributor / Authorized Reseller',
            battery_warranty_months=12,
            charger_warranty_months=12,
            service_type='Carry-in',
            warranty_source_url='https://www.apple.com/id/legal/warranty/products/mac-indonesian.html',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=macbook+air+m3",
            "shopee": "https://shopee.co.id/search?keyword=macbook+air+m3",
            "lazada": "https://www.lazada.co.id/catalog/?q=macbook+air+m3"
        },
        tags=["ultrabook", "fanless", "apple-silicon", "premium", "student"],
        release_year=2024,
        score_performance=85,
        score_camera=60,
        score_battery=97,
        score_display=90,
        score_build_quality=95,
        score_value=70,
        score_audio=82,
        score_software=92
    ),
    Product(
        id="lp-002",
        name="ASUS ROG Zephyrus G14 (2024)",
        brand="ASUS",
        category=ProductCategory.LAPTOP,
        price=28999000,
        image="https://images.unsplash.com/photo-1603302576837-37561b2e2302?w=600&auto=format&fit=crop&q=80",
        description="Laptop gaming ultraportable dengan AMD Ryzen 9, RTX 4060, dan layar OLED 120Hz.",
        specs=ProductSpecs(
            display="14\" 2.8K OLED, 2880x1800",
            processor="AMD Ryzen 9 8945HS",
            gpu="NVIDIA GeForce RTX 4060 Laptop GPU 8GB GDDR6 (ROG Boost 90W)",
            ram="16 GB / 32 GB LPDDR5X-6400 on board (Dual Channel)",
            storage="1 TB PCIe 4.0 SSD",
            battery="73 Wh",
            charging="180W AC Adapter, 100W USB-C Power Delivery",
            ports="1x Type-C USB 4, 1x USB 3.2 Gen 2 Type-C, 2x USB 3.2 Gen 2 Type-A, 1x HDMI 2.1, 1x MicroSD Reader, 1x 3.5mm Audio Jack",
            os="Windows 11 Home",
            weight="1.5 kg",
            connectivity="Wi-Fi 6E, Bluetooth 5.3",
            screen_size="14 inch",
            refresh_rate="120Hz OLED",
            resolution="2880 x 1800 (2.8K)",
            build_material="Aluminum Alloy (CNC-milled)",
            special_features="AniMe Matrix LED, ROG Nebula OLED, 100W USB-C PD",
            base_configuration="Ryzen 9 8945HS / RTX 4060 / 16 GB LPDDR5X / 1 TB SSD PCIe 4.0",
            variants_note="Harga acuan observasi toko resmi mengacu pada konfigurasi 16 GB RAM / 1 TB SSD. Varian RTX 4070 / 32 GB RAM belum terverifikasi harga resminya."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.5,
            total_reviews=5340,
            pros=["OLED 2.8K 120Hz HDR luar biasa", "RTX 4060 cukup untuk AAA gaming", "Portabel hanya 1.5kg", "Build quality CNC aluminum premium", "AniMe Matrix unik"],
            cons=["Harga premium untuk 14 inch", "Baterai hanya 4-5 jam saat gaming", "Webcam 720p kurang tajam"],
            summary="Laptop gaming portabel terbaik dengan layar OLED dan performa yang kuat."
        ),
        warranty=WarrantyInfo(
            duration_months=24,
            coverage="Kebijakan umum produsen mencakup 2 tahun garansi standar hardware global serta perlindungan tambahan kerusakan akibat kelalaian melalui ASUS VIP Perfect Warranty untuk ROG (menanggung 100% biaya jasa perbaikan dan 100% biaya suku cadang untuk satu klaim pada tahun pertama, sesuai syarat dan ketentuan program). Baterai dan adaptor standar 12 bulan. Ketentuan spesifik penerapan per SKU belum diverifikasi mandiri.",
            claim_ease=8,
            official_service_centers=180,
            score=85.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Produsen (PT ASUS Technology Indonesia)',
            battery_warranty_months=12,
            charger_warranty_months=12,
            service_type='Carry-in & On-site',
            warranty_source_url='https://www.asus.com/id/content/asus-vip-perfect-warranty/',
            verification_status='Kebijakan umum produsen terverifikasi, tetapi ketentuan SKU belum terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=asus+rog+zephyrus+g14+2024",
            "shopee": "https://shopee.co.id/search?keyword=asus+rog+zephyrus+g14+2024",
            "lazada": "https://www.lazada.co.id/catalog/?q=asus+rog+zephyrus+g14+2024"
        },
        tags=["gaming", "oled", "ultraportable", "rtx-4060", "creator"],
        release_year=2024,
        score_performance=92,
        score_camera=35,
        score_battery=65,
        score_display=96,
        score_build_quality=90,
        score_value=62,
        score_audio=85,
        score_software=75
    ),
    Product(
        id="lp-003",
        name="Lenovo ThinkPad X1 Carbon Gen 11",
        brand="Lenovo",
        category=ProductCategory.LAPTOP,
        price=24999000,
        image="https://images.unsplash.com/photo-1588872657578-7efd1f1555ed?w=600&auto=format&fit=crop&q=80",
        description="Laptop bisnis premium ultra-ringan dengan keyboard legendaris dan keamanan enterprise.",
        specs=ProductSpecs(
            display="14\" 2.8K OLED, 2880x1800",
            processor="Intel Core i7-1365U",
            gpu="Intel Iris Xe Graphics (Integrated)",
            ram="16 GB / 32 GB LPDDR5-6400MHz Soldered Dual Channel",
            storage="512 GB / 1 TB PCIe Gen4 SSD",
            battery="57 Wh (Up to 15 hours)",
            charging="Adaptor USB-C AC 65W (Rapid Charge 80% dlm 60 menit)",
            ports="2x Thunderbolt 4 / USB4 40Gbps, 2x USB 3.2 Gen 1 (1x Always On), 1x HDMI 2.1, 1x 3.5mm Audio Jack",
            os="Windows 11 Pro",
            weight="1.12 kg",
            connectivity="Wi-Fi 6E, Bluetooth 5.3, 4G LTE Optional",
            screen_size="14 inch",
            resolution="2880 x 1800 (2.8K)",
            build_material="Carbon Fiber + Magnesium Alloy",
            special_features="MIL-STD-810H, Fingerprint + IR Camera, TrackPoint",
            base_configuration="Intel Core i7-1365U / 16 GB LPDDR5 / 512 GB PCIe Gen4 SSD",
            variants_note="Harga acuan katalog belum terverifikasi mengacu pada konfigurasi RAM 16 GB / SSD 512 GB. Varian RAM 32 GB dan SSD 1 TB belum terverifikasi harga resminya."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.6,
            total_reviews=7120,
            pros=["Keyboard ThinkPad terbaik di industri", "Ultra-ringan 1.12kg", "Build MIL-STD tahan banting", "Layar OLED opsional gorgeous", "Fitur keamanan enterprise lengkap"],
            cons=["Harga sangat premium", "GPU integrated saja", "Speaker agak kecil"],
            summary="Laptop bisnis terbaik untuk profesional yang butuh durabilitas, keamanan, dan keyboard superior."
        ),
        warranty=WarrantyInfo(
            duration_months=36,
            coverage="Garansi resmi Lenovo Indonesia 3 tahun Premier Support On-Site (teknisi bersertifikasi datang langsung ke lokasi pengguna dengan respon prioritas). Baterai internal standar 12 bulan.",
            claim_ease=9,
            official_service_centers=200,
            score=92.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Produsen (PT Lenovo Indonesia)',
            battery_warranty_months=12,
            charger_warranty_months=12,
            service_type='On-site',
            warranty_source_url='https://www.lenovo.com/id/in/services/premier-support/',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=thinkpad+x1+carbon+gen+11",
            "shopee": "https://shopee.co.id/search?keyword=thinkpad+x1+carbon+gen+11",
            "lazada": "https://www.lazada.co.id/catalog/?q=thinkpad+x1+carbon+gen+11"
        },
        tags=["business", "ultrabook", "mil-std", "oled", "enterprise"],
        release_year=2023,
        score_performance=78,
        score_camera=65,
        score_battery=88,
        score_display=92,
        score_build_quality=97,
        score_value=55,
        score_audio=70,
        score_software=90
    ),
    Product(
        id="lp-004",
        name="Acer Aspire 5 (A515-58M)",
        brand="Acer",
        category=ProductCategory.LAPTOP,
        price=8499000,
        image="https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=600&auto=format&fit=crop&q=80",
        description="Laptop value-for-money untuk mahasiswa dan pekerja dengan Intel Core i5 Gen 13 dan layar IPS Full HD.",
        specs=ProductSpecs(
            display="15.6\" IPS FHD, 1920x1080",
            processor="Intel Core i5-1335U",
            gpu="Intel Iris Xe Graphics (80 EU)",
            ram="8 GB / 16 GB LPDDR5 4800MHz Dual-Channel (onboard)",
            storage="512 GB M.2 NVMe PCIe Gen4 SSD (Dual M.2 slot)",
            battery="50 Wh (Up to 10 hours)",
            charging="Adaptor AC 65W, mendukung 65W USB-C Power Delivery",
            ports="1x Thunderbolt 4 / USB-C, 2x USB 3.2 Gen 1 Type-A, 1x HDMI 2.1, 1x 3.5mm Audio Jack, 1x DC-in",
            os="Windows 11 Home",
            weight="1.7 kg",
            connectivity="Wi-Fi 6, Bluetooth 5.1",
            screen_size="15.6 inch",
            resolution="1920 x 1080 (FHD)",
            build_material="Aluminum Lid, Plastic Body",
            special_features="Fingerprint Reader, USB-C PD Charging",
            base_configuration="Intel Core i5-1335U / 8 GB LPDDR5 / 512 GB SSD PCIe Gen4",
            variants_note="Katalog mencatat varian RAM 8 GB / SSD 512 GB dengan harga acuan belum terverifikasi. Varian RAM 16 GB belum terverifikasi dan tidak diasumsikan berlaku pada SKU atau harga yang sama."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.2,
            total_reviews=11200,
            pros=["Harga sangat terjangkau", "DDR5 di harga segini jarang", "SSD 512GB lega", "Layar IPS cukup baik", "Port lengkap"],
            cons=["Build plastik kurang premium", "Layar kurang terang outdoor", "RAM terpatri di beberapa varian"],
            summary="Best value laptop untuk mahasiswa dan pekerja kantoran yang butuh performa cukup di budget terbatas."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Program resmi Acer Care format 1*3*0 mencakup 1 tahun suku cadang dan 3 tahun jasa servis di Acer Customer Service Center (ACSC). Baterai dan adaptor 12 bulan. Penerapan paket servis 3 tahun pada SKU acuan tertentu belum terverifikasi mutlak tanpa registrasi garansi.",
            claim_ease=7,
            official_service_centers=150,
            score=70.0,
            parts_warranty_months=12,
            labor_warranty_months=36,
            warranty_type='Resmi Produsen (PT Acer Indonesia)',
            battery_warranty_months=12,
            charger_warranty_months=12,
            service_type='Carry-in',
            warranty_source_url='https://www.acerid.com/acer-care-extended-warranty/',
            verification_status='Kebijakan umum produsen terverifikasi, tetapi ketentuan SKU belum terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=acer+aspire+5+a515",
            "shopee": "https://shopee.co.id/search?keyword=acer+aspire+5+a515",
            "lazada": "https://www.lazada.co.id/catalog/?q=acer+aspire+5+a515"
        },
        tags=["budget", "student", "value", "ddr5", "office"],
        release_year=2023,
        score_performance=68,
        score_camera=40,
        score_battery=72,
        score_display=65,
        score_build_quality=55,
        score_value=92,
        score_audio=55,
        score_software=72
    ),

    # ═══════════════════════════════════════════
    # TABLETS
    # ═══════════════════════════════════════════
    Product(
        id="tb-001",
        name="iPad Air M2 (2024)",
        brand="Apple",
        category=ProductCategory.TABLET,
        price=10999000,
        image="https://images.unsplash.com/photo-1544244015-0df4b3ffc6b0?w=600&auto=format&fit=crop&q=80",
        description="Tablet premium Apple dengan chip M2, layar Liquid Retina 11\", dan dukungan Apple Pencil Pro.",
        specs=ProductSpecs(
            display="11\" Liquid Retina IPS, 2360x1640",
            processor="Apple M2",
            gpu="Apple M2 10-core GPU",
            ram="8 GB",
            storage="128 GB / 256 GB / 512 GB / 1 TB",
            battery="28.93 Wh (Up to 10 hours)",
            charging="Pengisian daya via USB-C (Adaptor Daya 20W USB-C disertakan)",
            ports="1x USB-C (USB 3.1 Gen 2 hingga 10Gbps, DisplayPort)",
            camera="12MP Wide",
            os="iPadOS 17",
            weight="462g",
            connectivity="Wi-Fi 6E, Bluetooth 5.3, Optional 5G",
            screen_size="11 inch",
            resolution="2360 x 1640",
            build_material="100% Recycled Aluminum",
            special_features="Apple Pencil Pro, Magic Keyboard, Stage Manager",
            base_configuration="Apple M2 / 8 GB RAM / 128 GB Penyimpanan Flash",
            variants_note="Harga acuan katalog belum terverifikasi mengacu pada varian 128 GB Wi-Fi. Pilihan kapasitas 256 GB, 512 GB, dan 1 TB belum terverifikasi harga resminya."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.5,
            total_reviews=8400,
            pros=["Chip M2 super powerful", "Apple Pencil Pro untuk kreativitas", "Desain tipis dan ringan", "Ekosistem iPadOS matang"],
            cons=["Storage 128GB base sedikit", "Layar bukan OLED", "Magic Keyboard mahal terpisah"],
            summary="Tablet terbaik untuk kreativitas, catatan kuliah, dan produktivitas sehari-hari."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Garansi resmi Apple 1 tahun melalui distributor resmi (iBox / Digimap / Blibli). Klaim perbaikan di seluruh AASP resmi Indonesia. Baterai bawaan 12 bulan.",
            claim_ease=9,
            official_service_centers=45,
            score=88.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Distributor / Authorized Reseller',
            battery_warranty_months=12,
            charger_warranty_months=None,
            service_type='Carry-in',
            warranty_source_url='https://www.apple.com/id/legal/warranty/products/ipad-indonesian.html',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=ipad+air+m2+2024",
            "shopee": "https://shopee.co.id/search?keyword=ipad+air+m2+2024",
            "lazada": "https://www.lazada.co.id/catalog/?q=ipad+air+m2+2024"
        },
        tags=["tablet", "apple-pencil", "m2-chip", "creative", "student"],
        release_year=2024,
        score_performance=90,
        score_camera=60,
        score_battery=80,
        score_display=85,
        score_build_quality=92,
        score_value=68,
        score_audio=80,
        score_software=92
    ),
    Product(
        id="tb-002",
        name="Samsung Galaxy Tab S9 FE",
        brand="Samsung",
        category=ProductCategory.TABLET,
        price=6499000,
        image="https://images.unsplash.com/photo-1561154464-82e9adf32764?w=600&auto=format&fit=crop&q=80",
        description="Tablet Samsung mid-range dengan S Pen included, layar TFT 10.9\", dan IP68 water resistance.",
        specs=ProductSpecs(
            display="10.9\" TFT LCD, 2304x1440",
            processor="Exynos 1380",
            gpu="Mali-G68 MP5",
            ram="6 GB / 8 GB",
            storage="128 GB / 256 GB + microSD",
            battery="8000 mAh",
            charging="45W Fast Charging kabel via USB-C",
            ports="1x USB-C 2.0, Magnetic Pogo Pin Connector, slot microSD hingga 1TB",
            camera="8MP Rear + 12MP Front",
            os="Android 14 (One UI 6)",
            weight="523g",
            connectivity="Wi-Fi 6, Bluetooth 5.3",
            screen_size="10.9 inch",
            resolution="2304 x 1440",
            water_resistance="IP68",
            build_material="Aluminum Frame",
            special_features="S Pen Included, Samsung DeX, IP68",
            base_configuration="Exynos 1380 / 6 GB RAM / 128 GB UFS",
            variants_note="Varian Wi-Fi 6 GB / 128 GB. Versi seluler 5G atau model Tab S9 FE+ memiliki harga terpisah yang belum terverifikasi pada model ini."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.2,
            total_reviews=5600,
            pros=["S Pen sudah termasuk", "IP68 tahan air", "Baterai 8000mAh tahan lama", "MicroSD expandable", "Harga terjangkau"],
            cons=["Layar TFT bukan AMOLED", "Prosesor Exynos kurang kencang", "Kamera biasa saja"],
            summary="Tablet mid-range terbaik dengan S Pen included dan durabilitas IP68."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Garansi resmi SEIN 1 tahun hardware dan perbaikan. Stylus S-Pen bawaan dalam kotak terlindungi garansi 12 bulan bersama unit utama. Baterai 12 bulan.",
            claim_ease=8,
            official_service_centers=350,
            score=82.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Produsen (SEIN)',
            battery_warranty_months=12,
            charger_warranty_months=None,
            service_type='Carry-in',
            warranty_source_url='https://www.samsung.com/id/support/warranty/',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=samsung+galaxy+tab+s9+fe",
            "shopee": "https://shopee.co.id/search?keyword=samsung+galaxy+tab+s9+fe",
            "lazada": "https://www.lazada.co.id/catalog/?q=samsung+galaxy+tab+s9+fe"
        },
        tags=["tablet", "s-pen", "ip68", "value", "student"],
        release_year=2023,
        score_performance=65,
        score_camera=45,
        score_battery=90,
        score_display=72,
        score_build_quality=78,
        score_value=85,
        score_audio=65,
        score_software=80
    ),

    # ═══════════════════════════════════════════
    # TWS / EARBUDS
    # ═══════════════════════════════════════════
    Product(
        id="tw-001",
        name="Apple AirPods Pro 2 (USB-C)",
        brand="Apple",
        category=ProductCategory.TWS,
        price=3999000,
        image="https://images.unsplash.com/photo-1600294037681-c80b4cb5b434?w=600&auto=format&fit=crop&q=80",
        description="TWS premium Apple dengan ANC terbaik di kelasnya, Adaptive Audio, dan USB-C.",
        specs=ProductSpecs(
            display="N/A",
            battery="6h (ANC On) + 30h (Case)",
            charging="Pengisian USB-C, MagSafe, Qi Wireless, Apple Watch Charger",
            ports="Port USB-C pada charging case",
            driver_size="Custom Apple H2 Driver",
            anc="Active Noise Cancellation + Adaptive Transparency",
            codec="AAC, Spatial Audio with Head Tracking",
            weight="5.3g per earbud",
            connectivity="Bluetooth 5.3",
            water_resistance="IP54",
            build_material="Silicone Tips, Plastic Body",
            special_features="Conversation Awareness, Personalized Volume, USB-C MagSafe Case",
            base_configuration="Model Tunggal Standar (MagSafe Case USB-C)",
            variants_note="Model tunggal standar resmi Apple (tanpa varian memori/storage)."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.7,
            total_reviews=22300,
            pros=["ANC terbaik di TWS manapun", "Adaptive Audio game-changer", "Spatial Audio immersive", "USB-C universal", "Integrasi Apple sempurna"],
            cons=["Mahal untuk TWS", "Hanya optimal dengan device Apple", "Bass kurang kuat untuk bass-head"],
            summary="TWS terbaik untuk pengguna Apple dengan ANC dan fitur AI audio paling canggih."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Garansi resmi Apple 1 tahun untuk casing pengisi daya dan kedua earbud melalui AASP resmi Indonesia. Kerusakan cacat pabrik diselesaikan lewat penggantian komponen orisinal.",
            claim_ease=9,
            official_service_centers=45,
            score=88.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Distributor / Authorized Reseller',
            battery_warranty_months=12,
            charger_warranty_months=None,
            service_type='Carry-in',
            warranty_source_url='https://www.apple.com/id/legal/warranty/products/accessory-warranty-indonesian.html',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=airpods+pro+2+usb-c",
            "shopee": "https://shopee.co.id/search?keyword=airpods+pro+2+usb-c",
            "lazada": "https://www.lazada.co.id/catalog/?q=airpods+pro+2+usb-c"
        },
        tags=["tws", "anc", "apple", "premium", "spatial-audio"],
        release_year=2023,
        score_performance=70,
        score_camera=0,
        score_battery=82,
        score_display=0,
        score_build_quality=88,
        score_value=65,
        score_audio=95,
        score_software=92
    ),
    Product(
        id="tw-002",
        name="Sony WF-1000XM5",
        brand="Sony",
        category=ProductCategory.TWS,
        price=4399000,
        image="https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=600&auto=format&fit=crop&q=80",
        description="TWS audiophile-grade Sony dengan ANC terbaik, LDAC support, dan suara Hi-Res.",
        specs=ProductSpecs(
            display="N/A",
            battery="8h (ANC On) + 24h (Case)",
            charging="Pengisian USB-C & Qi Wireless, Cas cepat 3 menit utk 60 menit putar",
            ports="Port USB-C pada charging case",
            driver_size="8.4mm Dynamic Driver",
            anc="Dual Noise Sensor + Adaptive Sound Control",
            codec="LDAC, AAC, SBC, LC3",
            weight="5.9g per earbud",
            connectivity="Bluetooth 5.3",
            water_resistance="IPX4",
            build_material="Soft-fit Polyurethane Foam Tips",
            special_features="LDAC Hi-Res, Speak-to-Chat, DSEE Extreme, Multipoint",
            base_configuration="Model Tunggal Standar (Dual Dynamic Driver X, ANC)",
            variants_note="Model tunggal standar resmi Sony (tanpa varian memori/storage)."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.6,
            total_reviews=9800,
            pros=["Suara Hi-Res LDAC terbaik", "ANC sangat efektif", "Compact & ringan", "Multipoint connect 2 device", "Battery life sangat baik"],
            cons=["Harga paling mahal di TWS", "Foam tips cepat aus", "IPX4 bukan IP68"],
            summary="TWS audiophile terbaik dengan suara Hi-Res LDAC dan ANC kelas dunia."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Garansi resmi PT Sony Indonesia 1 tahun untuk unit earbuds dan charging case di Sony Authorized Service Center dengan melampirkan kartu garansi dan bukti pembelian resmi.",
            claim_ease=7,
            official_service_centers=80,
            score=75.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Produsen (PT Sony Indonesia)',
            battery_warranty_months=12,
            charger_warranty_months=None,
            service_type='Carry-in',
            warranty_source_url='https://www.sony.co.id/id/electronics/support/warranty',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=sony+wf-1000xm5",
            "shopee": "https://shopee.co.id/search?keyword=sony+wf-1000xm5",
            "lazada": "https://www.lazada.co.id/catalog/?q=sony+wf-1000xm5"
        },
        tags=["tws", "anc", "hi-res", "ldac", "audiophile"],
        release_year=2023,
        score_performance=70,
        score_camera=0,
        score_battery=88,
        score_display=0,
        score_build_quality=85,
        score_value=60,
        score_audio=98,
        score_software=82
    ),
    Product(
        id="tw-003",
        name="Samsung Galaxy Buds3 Pro",
        brand="Samsung",
        category=ProductCategory.TWS,
        price=3299000,
        image="https://images.unsplash.com/photo-1546435770-a3e426bf472b?w=600&auto=format&fit=crop&q=80",
        description="TWS Samsung terbaru dengan desain blade, ANC canggih, dan Galaxy AI features.",
        specs=ProductSpecs(
            display="N/A",
            battery="7h (ANC On) + 30h (Case)",
            charging="Pengisian USB-C & Qi Wireless Charging",
            ports="Port USB-C pada charging case",
            driver_size="10.5mm Planar + 6.1mm Tweeter (2-way)",
            anc="Adaptive ANC + Ambient Sound",
            codec="SSC HiFi, AAC, SBC, Scalable Codec",
            weight="5.4g per earbud",
            connectivity="Bluetooth 5.4",
            water_resistance="IP57",
            build_material="Blade Design, Glossy Finish",
            special_features="Galaxy AI Interpreter, 2-Way Speaker, 360 Audio, Blade Lights",
            base_configuration="Model Tunggal Standar (Dual Driver 2-way, Blade Light, ANC)",
            variants_note="Model tunggal standar resmi rilis 2024 (tanpa varian memori/storage)."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.3,
            total_reviews=4500,
            pros=["Desain blade stylish", "2-way speaker suara detail", "Galaxy AI interpreter unik", "IP57 tahan air", "360 Audio immersive"],
            cons=["Desain blade tidak nyaman untuk semua telinga", "Galaxy AI butuh Samsung phone", "Blade lights gimmicky"],
            summary="TWS Samsung paling canggih dengan desain blade dan fitur Galaxy AI."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Garansi resmi SEIN 1 tahun untuk unit earbuds dan charging case di Samsung Service Center resmi di seluruh Indonesia.",
            claim_ease=8,
            official_service_centers=350,
            score=82.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Produsen (SEIN)',
            battery_warranty_months=12,
            charger_warranty_months=None,
            service_type='Carry-in',
            warranty_source_url='https://www.samsung.com/id/support/warranty/',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=samsung+galaxy+buds3+pro",
            "shopee": "https://shopee.co.id/search?keyword=samsung+galaxy+buds3+pro",
            "lazada": "https://www.lazada.co.id/catalog/?q=samsung+galaxy+buds3+pro"
        },
        tags=["tws", "anc", "galaxy-ai", "blade-design", "2-way-speaker"],
        release_year=2024,
        score_performance=70,
        score_camera=0,
        score_battery=85,
        score_display=0,
        score_build_quality=80,
        score_value=72,
        score_audio=90,
        score_software=85
    ),

    # ═══════════════════════════════════════════
    # SMARTWATCHES
    # ═══════════════════════════════════════════
    Product(
        id="sw-001",
        name="Apple Watch Ultra 2",
        brand="Apple",
        category=ProductCategory.SMARTWATCH,
        price=15999000,
        image="https://images.unsplash.com/photo-1508685096489-7aacd43bd3b1?w=600&auto=format&fit=crop&q=80",
        description="Smartwatch paling tangguh Apple untuk adventure & diving dengan layar 2000 nits.",
        specs=ProductSpecs(
            display="1.93\" LTPO OLED Always-On, 502x410",
            processor="Apple S9 SiP",
            battery="Up to 36 hours (72h Low Power)",
            charging="Kabel Pengisian Cepat Magnetis USB-C (Fast Magnetic to USB-C)",
            ports="N/A",
            sensors="Heart Rate, ECG, SpO2, Temperature, Depth Gauge, Altimeter",
            weight="61.4g",
            connectivity="Wi-Fi, Bluetooth 5.3, UWB, LTE Cellular",
            screen_size="49mm",
            resolution="502 x 410",
            water_resistance="WR100 + EN13319 (Diving 40m)",
            build_material="Titanium Case, Sapphire Crystal",
            special_features="Double Tap, Precision GPS (L1+L5), Action Button, Siren 86dB",
            base_configuration="Kasus Titanium 49mm GPS + Cellular",
            variants_note="Konfigurasi tunggal 49mm Titanium GPS + Cellular (pilihan hanya pada jenis strap)."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.7,
            total_reviews=6800,
            pros=["Layar 2000 nits terbaca di matahari", "Build titanium super tangguh", "GPS paling akurat", "Fitur diving profesional", "Baterai 36 jam cukup"],
            cons=["Sangat mahal", "Ukuran 49mm terlalu besar untuk pergelangan kecil", "Hanya untuk iPhone"],
            summary="Smartwatch adventure terbaik untuk atlet, diver, dan outdoor enthusiast."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Garansi resmi Apple 1 tahun di AASP resmi Indonesia. Baterai bawaan 12 bulan. Kerusakan fisik, strap, dan penurunan kapasitas normal baterai akibat siklus pemakaian tidak ditanggung.",
            claim_ease=9,
            official_service_centers=45,
            score=88.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Distributor / Authorized Reseller',
            battery_warranty_months=12,
            charger_warranty_months=None,
            service_type='Carry-in',
            warranty_source_url='https://www.apple.com/id/legal/warranty/products/watch-indonesian.html',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=apple+watch+ultra+2",
            "shopee": "https://shopee.co.id/search?keyword=apple+watch+ultra+2",
            "lazada": "https://www.lazada.co.id/catalog/?q=apple+watch+ultra+2"
        },
        tags=["smartwatch", "adventure", "titanium", "diving", "premium"],
        release_year=2023,
        score_performance=90,
        score_camera=0,
        score_battery=85,
        score_display=95,
        score_build_quality=98,
        score_value=50,
        score_audio=75,
        score_software=92
    ),
    Product(
        id="sw-002",
        name="Samsung Galaxy Watch 7",
        brand="Samsung",
        category=ProductCategory.SMARTWATCH,
        price=4499000,
        image="https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=600&auto=format&fit=crop&q=80",
        description="Smartwatch Android terbaik dengan Wear OS 5, BioActive Sensor 3.0, dan AI health insights.",
        specs=ProductSpecs(
            display="1.3\" Super AMOLED Always-On, 432x432",
            processor="Exynos W1000 (3nm)",
            battery="Up to 40 hours",
            charging="Fast Wireless Charging Puck berbasis WPC (10W)",
            ports="N/A",
            sensors="BioActive 3.0 (Heart Rate, ECG, BIA, SpO2, Temperature)",
            weight="33.8g (40mm)",
            connectivity="Wi-Fi, Bluetooth 5.3, NFC, LTE Optional",
            screen_size="40mm / 44mm",
            resolution="432 x 432",
            water_resistance="5ATM + IP68 + MIL-STD-810H",
            build_material="Armor Aluminum, Sapphire Crystal",
            special_features="Galaxy AI Health, Energy Score, Sleep Coaching, Wear OS 5",
            base_configuration="Kasus Aluminium 40mm Bluetooth",
            variants_note="Konfigurasi standar 40mm Bluetooth. Varian 44mm atau LTE memiliki harga terpisah yang belum diverifikasi."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.3,
            total_reviews=7200,
            pros=["Exynos W1000 3nm super smooth", "Galaxy AI health insights berguna", "Wear OS 5 fluid", "BioActive sensor lengkap", "Harga reasonable"],
            cons=["Baterai 1-2 hari saja", "Bezel agak tebal", "Google Assistant kadang lambat"],
            summary="Smartwatch Android terbaik dengan health tracking terlengkap dan prosesor 3nm tercepat."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Garansi resmi SEIN 1 tahun hardware jam tangan pintar di Samsung Service Center resmi seluruh Indonesia. Baterai bawaan terlindungi 12 bulan.",
            claim_ease=8,
            official_service_centers=350,
            score=82.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Produsen (SEIN)',
            battery_warranty_months=12,
            charger_warranty_months=None,
            service_type='Carry-in',
            warranty_source_url='https://www.samsung.com/id/support/warranty/',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=samsung+galaxy+watch+7",
            "shopee": "https://shopee.co.id/search?keyword=samsung+galaxy+watch+7",
            "lazada": "https://www.lazada.co.id/catalog/?q=samsung+galaxy+watch+7"
        },
        tags=["smartwatch", "wear-os", "galaxy-ai", "health", "3nm"],
        release_year=2024,
        score_performance=82,
        score_camera=0,
        score_battery=70,
        score_display=88,
        score_build_quality=82,
        score_value=78,
        score_audio=60,
        score_software=85
    ),

    # ═══════════════════════════════════════════
    # ADDITIONAL SMARTPHONES (mid-range)
    # ═══════════════════════════════════════════
    Product(
        id="sm-006",
        name="Samsung Galaxy A55 5G",
        brand="Samsung",
        category=ProductCategory.SMARTPHONE,
        price=6499000,
        image="https://images.unsplash.com/photo-1580910051074-3eb694886505?w=600&auto=format&fit=crop&q=80",
        description="Mid-range Samsung terbaik dengan layar Super AMOLED 120Hz, Exynos 1480, dan IP67.",
        specs=ProductSpecs(
            display="6.6\" Super AMOLED, 2340x1080",
            processor="Samsung Exynos 1480",
            gpu="Xclipse 530 (AMD RDNA2)",
            ram="8 GB / 12 GB",
            storage="128 GB / 256 GB + microSD",
            battery="5000 mAh",
            charging="25W Fast Charging Kabel (Super Fast Charging)",
            ports="USB Type-C 2.0, OTG",
            camera="50MP + 12MP + 5MP",
            os="Android 14 (One UI 6.1)",
            weight="213g",
            connectivity="5G, Wi-Fi 6, Bluetooth 5.3",
            refresh_rate="120Hz",
            resolution="2340 x 1080 (FHD+)",
            water_resistance="IP67",
            build_material="Glass Back, Metal Frame",
            special_features="4 Gen OS Update, 5 Gen Security, Samsung Knox",
            base_configuration="8 GB RAM / 256 GB UFS 3.1",
            variants_note="Tersedia varian 8 GB / 128 GB (Rp5.999.000) resmi Samsung Newsroom ID."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.3,
            total_reviews=9800,
            pros=["Layar AMOLED tajam dan cerah", "IP67 di harga mid-range", "4 generasi OS update", "Kamera utama 50MP baik", "Build quality premium glass-metal"],
            cons=["Exynos 1480 kurang untuk heavy gaming", "Charging hanya 25W", "Kamera ultrawide biasa saja"],
            summary="Mid-range Samsung terbaik dengan durabilitas, update panjang, dan layar AMOLED."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Garansi resmi SEIN 1 tahun hardware dan software manufaktur di Samsung Service Center resmi seluruh Indonesia. Baterai bawaan 12 bulan.",
            claim_ease=8,
            official_service_centers=350,
            score=82.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Produsen (SEIN)',
            battery_warranty_months=12,
            charger_warranty_months=None,
            service_type='Carry-in',
            warranty_source_url='https://www.samsung.com/id/support/warranty/',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=samsung+galaxy+a55+5g",
            "shopee": "https://shopee.co.id/search?keyword=samsung+galaxy+a55+5g",
            "lazada": "https://www.lazada.co.id/catalog/?q=samsung+galaxy+a55+5g"
        },
        tags=["mid-range", "5g", "ip67", "amoled", "long-update"],
        release_year=2024,
        score_performance=72,
        score_camera=72,
        score_battery=82,
        score_display=82,
        score_build_quality=80,
        score_value=85,
        score_audio=70,
        score_software=85
    ),

    # ═══════════════════════════════════════════
    # ADDITIONAL LAPTOP (budget gaming)
    # ═══════════════════════════════════════════
    Product(
        id="lp-005",
        name="Lenovo LOQ 15IRX9",
        brand="Lenovo",
        category=ProductCategory.LAPTOP,
        price=13999000,
        image="https://images.unsplash.com/photo-1593642632823-8f785ba67e45?w=600&auto=format&fit=crop&q=80",
        description="Laptop gaming budget dengan Intel Core i5 Gen 13, RTX 4050, dan layar 144Hz.",
        specs=ProductSpecs(
            display="15.6\" IPS FHD, 1920x1080",
            processor="Intel Core i5-13450HX",
            gpu="NVIDIA GeForce RTX 4050 6GB GDDR6 (Boost 2370MHz, TGP 105W)",
            ram="16 GB DDR5-4800MHz (2x SO-DIMM, upgradeable to 32GB Dual Channel)",
            storage="512 GB PCIe Gen4 SSD",
            battery="60 Wh",
            charging="170W Slim Tip AC Adapter, 140W USB-C PD Fast Charge",
            ports="1x USB-C 3.2 Gen 2 (140W PD & DP 1.4), 3x USB-A 3.2 Gen 1, 1x HDMI 2.1, 1x RJ-45 LAN, 1x 3.5mm Audio Jack",
            os="Windows 11 Home",
            weight="2.38 kg",
            connectivity="Wi-Fi 6, Bluetooth 5.1",
            screen_size="15.6 inch",
            refresh_rate="144Hz",
            resolution="1920 x 1080 (FHD)",
            build_material="Plastic Body, Metal Lid",
            special_features="Nahimic Audio, Lenovo LA AI Chip, 100W PD Charging",
            base_configuration="Intel Core i5-13450HX / RTX 4050 / 16 GB DDR5 / 512 GB PCIe 4.0 SSD",
            variants_note="Harga acuan observasi toko resmi mengacu pada konfigurasi 16 GB RAM / 512 GB SSD. Konfigurasi prosesor atau kapasitas RAM lain belum terverifikasi harga resminya."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.2,
            total_reviews=6800,
            pros=["RTX 4050 bisa main AAA games", "Harga paling value di kelas gaming", "Layar 144Hz smooth", "DDR5 + SSD NVMe Gen4 cepat", "Thermal cukup baik"],
            cons=["Build quality plastik", "Layar kurang terang (250 nits)", "Speaker biasa saja", "Agak berat 2.38kg"],
            summary="Best value gaming laptop untuk entry-level gamer yang butuh RTX 4050 di budget terbatas."
        ),
        warranty=WarrantyInfo(
            duration_months=24,
            coverage="Garansi resmi Lenovo Indonesia 2 tahun Premium Care On-Site + 2 tahun Accidental Damage Protection (ADP) menanggung perbaikan akibat tumpahan cairan atau benturan tak sengaja.",
            claim_ease=8,
            official_service_centers=200,
            score=85.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Produsen (PT Lenovo Indonesia)',
            battery_warranty_months=12,
            charger_warranty_months=12,
            service_type='On-site',
            warranty_source_url='https://www.lenovo.com/id/in/services/premium-care/',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=lenovo+loq+15irx9",
            "shopee": "https://shopee.co.id/search?keyword=lenovo+loq+15irx9",
            "lazada": "https://www.lazada.co.id/catalog/?q=lenovo+loq+15irx9"
        },
        tags=["gaming", "budget", "rtx-4050", "144hz", "value"],
        release_year=2024,
        score_performance=80,
        score_camera=30,
        score_battery=55,
        score_display=70,
        score_build_quality=60,
        score_value=88,
        score_audio=55,
        score_software=72
    ),

    # ═══════════════════════════════════════════
    # ADDITIONAL TWS (budget)
    # ═══════════════════════════════════════════
    Product(
        id="tw-004",
        name="QCY MeloBuds ANC (HT05)",
        brand="QCY",
        category=ProductCategory.TWS,
        price=349000,
        image="https://images.unsplash.com/photo-1572536147248-ac59a8abfa4b?w=600&auto=format&fit=crop&q=80",
        description="TWS budget dengan ANC aktif, driver 10mm, dan baterai 30 jam — dibawah 400 ribu.",
        specs=ProductSpecs(
            display="N/A",
            battery="7.5h (ANC On) + 30h (Case)",
            charging="Pengisian daya via kabel USB-C (5V/1A)",
            ports="Port USB-C pada charging case",
            driver_size="10mm Dynamic Driver",
            anc="Hybrid ANC 40dB",
            codec="AAC, SBC",
            weight="4.7g per earbud",
            connectivity="Bluetooth 5.2",
            water_resistance="IPX5",
            build_material="Plastic, Silicone Tips",
            special_features="Low Latency Game Mode, Mode Transparansi, 6 Mikrofon ENC Noise Reduction, Kustomisasi via QCY App & Equalizer",
            base_configuration="Model Tunggal Standar (10mm Driver, 40 dB Hybrid ANC, Bluetooth 5.2)",
            variants_note="Model tunggal standar QCY HT05 (tanpa varian memori/storage)."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.1,
            total_reviews=15600,
            pros=["Harga sangat murah", "ANC berfungsi di harga segini", "Baterai tahan lama", "Nyaman di telinga", "App QCY cukup lengkap"],
            cons=["Build quality plastik tipis", "Mikrofon biasa saja untuk call", "Bass kurang dalam", "Tidak ada LDAC"],
            summary="TWS budget terbaik yang punya ANC aktif dengan harga di bawah 400 ribu."
        ),
        warranty=WarrantyInfo(
            duration_months=6,
            coverage="Garansi 6 bulan distributor toko resmi e-commerce QCY Indonesia. Klaim kerusakan cacat pabrik ditangani via retur tukar unit baru. Adaptor charger berdaya tinggi di luar 5V/1A dilarang.",
            claim_ease=4,
            official_service_centers=20,
            score=40.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Garansi distributor atau penjual tertentu',
            battery_warranty_months=None,
            charger_warranty_months=None,
            service_type='Kirim ke Distributor',
            warranty_source_url='https://www.tokopedia.com/qcyofficial',
            verification_status='Garansi distributor atau penjual tertentu'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=qcy+melobuds+anc",
            "shopee": "https://shopee.co.id/search?keyword=qcy+melobuds+anc",
            "lazada": "https://www.lazada.co.id/catalog/?q=qcy+melobuds+anc"
        },
        tags=["tws", "budget", "anc", "value", "affordable"],
        release_year=2024,
        score_performance=45,
        score_camera=0,
        score_battery=85,
        score_display=0,
        score_build_quality=40,
        score_value=97,
        score_audio=62,
        score_software=50
    ),

    # ═══════════════════════════════════════════
    # ADDITIONAL SMARTWATCH (budget)
    # ═══════════════════════════════════════════
    Product(
        id="sw-003",
        name="Amazfit GTR 4",
        brand="Amazfit",
        category=ProductCategory.SMARTWATCH,
        price=2999000,
        image="https://images.unsplash.com/photo-1510017803434-a899398421b3?w=600&auto=format&fit=crop&q=80",
        description="Smartwatch premium-look dengan AMOLED display, GPS dual-band, dan baterai 14 hari.",
        specs=ProductSpecs(
            display="1.43\" AMOLED, 466x466",
            processor="Custom Zepp OS Chip",
            battery="Up to 14 days",
            charging="Magnetic Charging Base (durasi pengisian penuh ~2 jam)",
            ports="N/A",
            sensors="BioTracker 4.0 PPG, SpO2, Accelerometer, Gyro, Barometer",
            weight="52g (without strap)",
            connectivity="Wi-Fi, Bluetooth 5.0, GPS",
            screen_size="46mm",
            resolution="466 x 466",
            water_resistance="5ATM",
            build_material="Aluminum Alloy, Glass",
            special_features="Zepp OS, 150+ Sports Modes, Alexa Built-in, Route Navigation",
            base_configuration="Kasus Aluminium 46mm AMOLED GPS",
            variants_note="Konfigurasi standar 46mm dengan bodi aluminium dan sensor BioTracker 4.0."
        ),
        review_sentiment=ReviewSentiment(
            overall_score=4.3,
            total_reviews=8900,
            pros=["Baterai 14 hari luar biasa", "Layar AMOLED tajam", "GPS dual-band akurat", "Desain premium dengan harga terjangkau", "150+ sport modes"],
            cons=["App ecosystem terbatas", "Notifikasi reply terbatas", "Zepp OS kurang fleksibel"],
            summary="Smartwatch best-value dengan baterai marathon, layar AMOLED, dan GPS akurat."
        ),
        warranty=WarrantyInfo(
            duration_months=12,
            coverage="Garansi resmi distributor Amazfit Indonesia 1 tahun melalui mitra servis Unicom Care. Kerusakan mesin/layar akibat cacat pabrik diselesaikan lewat penggantian unit (replacement). Strap tidak bergaransi.",
            claim_ease=6,
            official_service_centers=50,
            score=62.0,
            parts_warranty_months=None,
            labor_warranty_months=None,
            warranty_type='Resmi Distributor / Authorized Reseller',
            battery_warranty_months=None,
            charger_warranty_months=None,
            service_type='Carry-in',
            warranty_source_url='https://www.amazfit.co.id/pages/warranty',
            verification_status='Ketentuan spesifik SKU terverifikasi'
        ),
        marketplace_links={
            "tokopedia": "https://www.tokopedia.com/search?q=amazfit+gtr+4",
            "shopee": "https://shopee.co.id/search?keyword=amazfit+gtr+4",
            "lazada": "https://www.lazada.co.id/catalog/?q=amazfit+gtr+4"
        },
        tags=["smartwatch", "amoled", "14-day-battery", "gps", "value"],
        release_year=2023,
        score_performance=65,
        score_camera=0,
        score_battery=95,
        score_display=82,
        score_build_quality=72,
        score_value=90,
        score_audio=40,
        score_software=60
    ),
]

# Modular batches (app/data/catalog_batches/*.json). `PRODUCTS` stays the 20 curated products that mirror the
# frontend static dataset; `ALL_PRODUCTS` adds the batches and is what the API fallback and the seeder use.
BATCH_PRODUCTS: list[Product] = load_catalog_batches()
_curated_ids = {p.id for p in PRODUCTS}
for _product in BATCH_PRODUCTS:
    if _product.id in _curated_ids:
        raise ValueError(f"Batch product id {_product.id!r} duplicates a curated product")
ALL_PRODUCTS: list[Product] = PRODUCTS + BATCH_PRODUCTS


def get_all_products() -> list[Product]:
    return ALL_PRODUCTS


def get_product_by_id(product_id: str) -> Product | None:
    for p in ALL_PRODUCTS:
        if p.id == product_id:
            return p
    return None


def get_products_by_category(category: str) -> list[Product]:
    return [p for p in ALL_PRODUCTS if p.category.value == category]


def get_unique_brands() -> list[str]:
    return sorted(set(p.brand for p in ALL_PRODUCTS))


def get_unique_tags() -> list[str]:
    tags = set()
    for p in ALL_PRODUCTS:
        tags.update(p.tags)
    return sorted(tags)


def search_products(query: str) -> list[Product]:
    q = query.lower()
    results = []
    for p in ALL_PRODUCTS:
        if (q in p.name.lower() or
            q in p.brand.lower() or
            q in p.description.lower() or
            any(q in tag for tag in p.tags)):
            results.append(p)
    return results
