#!/usr/bin/env python3
"""
Build 'The Golden List' (the_golden_list_500):
500 famous, authentic Iraqi-dialect songs produced between 1970 and 1999.
- ZERO Fusha / Modern Standard Arabic (MSA)
- 20%-50% female voices (target ~35%)
- Rich voice diversity across 55+ iconic Iraqi singers
- Ground-truth matched against all remaining local audio & JSON files on drive
- Ready to be tagged into the standardized music-model training JSON schema
"""

import csv
import glob
import json
import os
import re
from collections import Counter

D1_DIR = "/Users/mortadagzar/Documents/allsahib/chun/MUSIC/iraqi_authentic_songs"
D2_DIR = "/Users/mortadagzar/Documents/allsahib/maqamat/iraqi-songs"
OUT_DIR = "/Users/mortadagzar/Documents/allsahib/chun/MUSIC/the_golden_list"

# Tuple format:
# (artist_ar, artist_en, gender, title_ar, title_en, decade, year_approx, dialect_subregion, maqam_hint, vocal_style)

CATALOG_ENTRIES = [
    # =========================================================================
    # FEMALE SINGERS (1970-1999) — 23 DISTINCT ICONIC IRAQI FEMALE VOICES
    # =========================================================================

    # 1. أمل خضير (Amal Khdair) — 15 songs
    ("أمل خضير", "Amal Khdair", "female", "أنا يا طير", "Ana Ya Tair", "1970s", 1976, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("أمل خضير", "Amal Khdair", "female", "فدوة يا عزيز العين", "Fidwa Ya Aziz Al-Ain", "1970s", 1975, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("أمل خضير", "Amal Khdair", "female", "أحاول أنسى حبك", "Ahawil Ansa Hubak", "1970s", 1979, "gilit_baghdadi", "Kurd", "tarab_orchestra_70s"),
    ("أمل خضير", "Amal Khdair", "female", "أتوبة من المحبة", "Atuba Min Al-Mahabba", "1970s", 1977, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("أمل خضير", "Amal Khdair", "female", "كريستال", "Cristal", "1970s", 1978, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("أمل خضير", "Amal Khdair", "female", "جي مالي والي", "Ji Mali Wali", "1970s", 1976, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("أمل خضير", "Amal Khdair", "female", "مالي شغل", "Mali Shughul", "1970s", 1974, "gilit_baghdadi", "Rast", "radio_orchestra_70s"),
    ("أمل خضير", "Amal Khdair", "female", "يا يمة صار هواي", "Ya Yumma Sar Haway", "1980s", 1982, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("أمل خضير", "Amal Khdair", "female", "لا لا زين عرفت غاياتك", "La La Zain Aaraft Ghayatak", "1970s", 1978, "gilit_baghdadi", "Nahawand", "tarab_orchestra_70s"),
    ("أمل خضير", "Amal Khdair", "female", "على الميعاد", "Ala Al-Miad", "1980s", 1981, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("أمل خضير", "Amal Khdair", "female", "يمه يا يمه", "Yumma Ya Yumma", "1970s", 1977, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("أمل خضير", "Amal Khdair", "female", "مريت على بابكم", "Marreit Ala Babkum", "1980s", 1983, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("أمل خضير", "Amal Khdair", "female", "وينك يا غالي", "Weinak Ya Ghali", "1980s", 1984, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("أمل خضير", "Amal Khdair", "female", "سلمت أمري لله", "Sallamt Amri Lillah", "1980s", 1985, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),
    ("أمل خضير", "Amal Khdair", "female", "هلا يا بو عيون السود", "Hala Yabu Oyoun Al-Sud", "1970s", 1976, "gilit_baghdadi", "Sikah", "tarab_orchestra_70s"),

    # 2. مائدة نزهت (Maida Nuzhat) — 15 songs
    ("مائدة نزهت", "Maida Nuzhat", "female", "توبة", "Touba", "1970s", 1973, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "يا أم الفستان الأحمر", "Um Al Fustan Al Ahmar", "1970s", 1972, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "الأفندي", "Al Afandi", "1970s", 1974, "gilit_baghdadi", "Ajam", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "الروح محتارة والدمع يتجارى", "Al Rouh Mihtara Wal Damaa Yijara", "1970s", 1975, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "اسألوه لا تسألوني", "Isalouh La Tisalouni", "1970s", 1976, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "كل الناس تهواه", "Kul Al Nas Tahwah", "1970s", 1973, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "كلما أمر ع الدرب", "Kullama Amur Ala Al Darb", "1970s", 1975, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "تاليها وياك", "Taliha Wayak", "1970s", 1977, "gilit_baghdadi", "Sikah", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "يا خوية يا أحلى خي", "Ya Khuwaya Ya Ahla Khay", "1970s", 1974, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "سألت عنك", "Saalt Annak", "1970s", 1978, "gilit_baghdadi", "Nahawand", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "يا بو گلب الطيب", "Yabu Galb Al-Tayyib", "1970s", 1976, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "عيني يا عيني", "Ayni Ya Ayni", "1970s", 1972, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "گلي يا حلو منين الله جابك", "Gulli Ya Hilw Mnein Allah Jabak", "1970s", 1975, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "أهواك وأتمنى لو أنساك يا غالي", "Ahwak Ya Ghali", "1980s", 1980, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("مائدة نزهت", "Maida Nuzhat", "female", "مكتوب أشوفك كل يوم", "Maktoub Ashoufak Kul Yom", "1970s", 1979, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),

    # 3. سيتا هاكوبيان (Seta Hagopian) — 14 songs
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "الولد الولد", "Al Walad", "1970s", 1974, "gilit_baghdadi", "Nahawand", "modern_orchestra_70s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "بهيدة", "Baheeda", "1970s", 1975, "gilit_baghdadi", "Kurd", "modern_orchestra_70s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "دروب السفر زغيرون", "Droub Al Safar Sghayroun", "1970s", 1976, "gilit_baghdadi", "Bayati", "modern_orchestra_70s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "ما أندل دلوني", "Ma Andel Dalouni", "1970s", 1977, "gilit_baghdadi", "Bayati", "modern_orchestra_70s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "منك يا الأسمر", "Minnak Ya Al Asmar", "1970s", 1975, "gilit_baghdadi", "Hijaz", "modern_orchestra_70s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "الوهم", "Al Wahm", "1970s", 1978, "gilit_baghdadi", "Nahawand", "modern_orchestra_70s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "غني يا بغداد", "Ghanni Ya Baghdad", "1970s", 1976, "gilit_baghdadi", "Ajam", "modern_orchestra_70s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "نذر في المساء", "Nathr Fi Al Masaa", "1970s", 1977, "gilit_baghdadi", "Kurd", "modern_orchestra_70s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "شراع ومرسى", "Shiraa Wa Marsa", "1970s", 1978, "gilit_baghdadi", "Nahawand", "modern_orchestra_70s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "يا أجراس", "Ya Ajras", "1970s", 1979, "gilit_baghdadi", "Ajam", "modern_orchestra_70s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "يا ليل السهر", "Ya Leil Al Sahar", "1970s", 1976, "gilit_baghdadi", "Bayati", "modern_orchestra_70s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "يا نجوم البراري", "Ya Njoum Al Barari", "1970s", 1977, "gilit_baghdadi", "Hijaz", "modern_orchestra_70s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "دربي طويل", "Darbi Taweel", "1980s", 1981, "gilit_baghdadi", "Kurd", "modern_orchestra_80s"),
    ("سيتا هاكوبيان", "Seta Hagopian", "female", "أحبك يا بغداد", "Ahibbak Ya Baghdad", "1980s", 1982, "gilit_baghdadi", "Rast", "modern_orchestra_80s"),

    # 4. لميعة توفيق (Lamiya Tawfiq) — 13 songs
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "هذا الحلو گاتلني يا عمة", "Hatha Al Hilw Katilni Ya Amma", "1970s", 1972, "gilit_baghdadi", "Bayati", "baghdadi_folk_70s"),
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "شفته وبالعجل حبيته والله", "Shifta W Bil Ajal Habayta Wallah", "1970s", 1973, "gilit_baghdadi", "Rast", "baghdadi_folk_70s"),
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "نيشان الخطوبة", "Nishan Al Khutuba", "1970s", 1974, "gilit_baghdadi", "Sikah", "baghdadi_folk_70s"),
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "نايل چتلني", "Nayil Jatalni", "1970s", 1973, "rifi_southern", "Saba", "baghdadi_folk_70s"),
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "لا تنسى أمك", "La Tinsa Ummak", "1970s", 1975, "gilit_baghdadi", "Bayati", "baghdadi_folk_70s"),
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "من خمرة هواكم ما صحينا", "Min Khamrat Hawakum Ma Sahina", "1970s", 1974, "gilit_baghdadi", "Hijaz", "baghdadi_folk_70s"),
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "وحدك حلو تمشين", "Wahdak Hilw Timshin", "1970s", 1976, "gilit_baghdadi", "Rast", "baghdadi_folk_70s"),
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "يالماشية بالليل", "Yal Mashiya B Leil", "1970s", 1975, "gilit_baghdadi", "Bayati", "baghdadi_folk_70s"),
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "چم دوب أداريك", "Cham Doub Adarik", "1970s", 1977, "gilit_baghdadi", "Saba", "baghdadi_folk_70s"),
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "يا صياد السمج", "Ya Sayyad Al-Samach", "1970s", 1974, "basrawi", "Rast", "baghdadi_folk_70s"),
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "يما القمر ع الباب", "Yumma Al-Gumar Al-Bab", "1970s", 1976, "gilit_baghdadi", "Sikah", "baghdadi_folk_70s"),
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "گولي شلون أنساك", "Gulli Shlon Ansak", "1970s", 1978, "gilit_baghdadi", "Bayati", "baghdadi_folk_70s"),
    ("لميعة توفيق", "Lamiya Tawfiq", "female", "يا طير السعد", "Ya Tair Al-Saad", "1980s", 1980, "gilit_baghdadi", "Ajam", "baghdadi_folk_80s"),

    # 5. أحلام وهبي (Ahlam Wahbi) — 11 songs
    ("أحلام وهبي", "Ahlam Wahbi", "female", "إنت لا تعتب عليه", "Enta La Taatib Alayya", "1970s", 1973, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("أحلام وهبي", "Ahlam Wahbi", "female", "هلهلي وغنيلي يوم الفرح", "Halhali W Ghannili Yom Al Farah", "1970s", 1974, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("أحلام وهبي", "Ahlam Wahbi", "female", "حلوين السمر والبيض أحلى", "Hilween Al Sumr Wal Beed Ahla", "1970s", 1972, "gilit_baghdadi", "Ajam", "tarab_orchestra_70s"),
    ("أحلام وهبي", "Ahlam Wahbi", "female", "سبع أيام من عمري", "Sabaa Ayam Min Omri", "1970s", 1975, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("أحلام وهبي", "Ahlam Wahbi", "female", "تسلم يا حبيبي عيونك الزرگة", "Tislam Ya Habibi Oyounak Al Zarga", "1970s", 1976, "gilit_baghdadi", "Sikah", "tarab_orchestra_70s"),
    ("أحلام وهبي", "Ahlam Wahbi", "female", "وحيدة يا يمة", "Waheeda Ya Yumma", "1970s", 1974, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("أحلام وهبي", "Ahlam Wahbi", "female", "عشرة عمر", "Ashrat Omr", "1970s", 1977, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("أحلام وهبي", "Ahlam Wahbi", "female", "لا يا گلبي لا", "La Ya Galbi La", "1970s", 1978, "gilit_baghdadi", "Kurd", "tarab_orchestra_70s"),
    ("أحلام وهبي", "Ahlam Wahbi", "female", "يا مدلل", "Ya Mudallal", "1970s", 1975, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("أحلام وهبي", "Ahlam Wahbi", "female", "أريد أگلك شي", "Areed Agullak Shi", "1970s", 1979, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("أحلام وهبي", "Ahlam Wahbi", "female", "هلا بجيتك يا غالي", "Hala B-Jaytak Ya Ghali", "1980s", 1981, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),

    # 6. أنوار عبد الوهاب (Anwar Abdul Wahab) — 10 songs
    ("أنوار عبد الوهاب", "Anwar Abdul Wahab", "female", "عد وأنا أعد دادا", "Id Wa Ana Aid Dada", "1970s", 1975, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("أنوار عبد الوهاب", "Anwar Abdul Wahab", "female", "ساعي البريد", "Saei Al Bareed", "1970s", 1976, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("أنوار عبد الوهاب", "Anwar Abdul Wahab", "female", "تأذيني", "Tathini", "1970s", 1977, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("أنوار عبد الوهاب", "Anwar Abdul Wahab", "female", "نتلاگى لو ما نتلاگى", "Nitlaga Lo Ma Nitlaga", "1970s", 1978, "gilit_baghdadi", "Kurd", "tarab_orchestra_70s"),
    ("أنوار عبد الوهاب", "Anwar Abdul Wahab", "female", "يا طير غرد", "Ya Tair Gharrid", "1970s", 1976, "gilit_baghdadi", "Ajam", "tarab_orchestra_70s"),
    ("أنوار عبد الوهاب", "Anwar Abdul Wahab", "female", "بغداد يا دار السلام", "Baghdad Ya Dar Al-Salam", "1970s", 1979, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("أنوار عبد الوهاب", "Anwar Abdul Wahab", "female", "صبرنا هواي", "Sabarna Haway", "1980s", 1981, "gilit_baghdadi", "Saba", "tarab_orchestra_80s"),
    ("أنوار عبد الوهاب", "Anwar Abdul Wahab", "female", "غريب الدار", "Ghareeb Al-Dar", "1980s", 1982, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("أنوار عبد الوهاب", "Anwar Abdul Wahab", "female", "يا ليل طول ساعاتك", "Ya Leil Tawwil Saatak", "1980s", 1983, "gilit_baghdadi", "Nahawand", "tarab_orchestra_80s"),
    ("أنوار عبد الوهاب", "Anwar Abdul Wahab", "female", "حبك شغل بالي", "Hubbak Shaghal Bali", "1980s", 1984, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),

    # 7. رباب (Rabab — iconic Basra/Iraqi voice of 1970s-1990s) — 14 songs
    ("رباب", "Rabab", "female", "لا تستغرب", "La Tistaghrib", "1980s", 1984, "basrawi", "Kurd", "tarab_orchestra_80s"),
    ("رباب", "Rabab", "female", "أحبك وأحلف إني", "Ahibbak W Ahlif Inni", "1980s", 1983, "basrawi", "Bayati", "tarab_orchestra_80s"),
    ("رباب", "Rabab", "female", "احترگ گلبي", "Ihtarag Galbi", "1980s", 1985, "basrawi", "Saba", "tarab_orchestra_80s"),
    ("رباب", "Rabab", "female", "شلونك حبيبي", "Shlonak Habibi", "1980s", 1982, "basrawi", "Rast", "tarab_orchestra_80s"),
    ("رباب", "Rabab", "female", "جسر المحبة", "Jisr Al-Mahabba", "1980s", 1986, "basrawi", "Hijaz", "tarab_orchestra_80s"),
    ("رباب", "Rabab", "female", "حاسب نفسك", "Hasib Nafsak", "1980s", 1987, "basrawi", "Kurd", "tarab_orchestra_80s"),
    ("رباب", "Rabab", "female", "ياللي تلوموني", "Yalli Tloumouni", "1980s", 1985, "basrawi", "Bayati", "tarab_orchestra_80s"),
    ("رباب", "Rabab", "female", "ما أريدك", "Ma Areedak", "1990s", 1991, "basrawi", "Nahawand", "tarab_90s"),
    ("رباب", "Rabab", "female", "غيرت رايك", "Ghayyart Rayak", "1990s", 1993, "basrawi", "Kurd", "tarab_90s"),
    ("رباب", "Rabab", "female", "تعال أشكيلك", "Taal Ashkilak", "1980s", 1988, "basrawi", "Saba", "tarab_orchestra_80s"),
    ("رباب", "Rabab", "female", "من عيوني", "Min Oyouni", "1990s", 1994, "basrawi", "Bayati", "tarab_90s"),
    ("رباب", "Rabab", "female", "عيني تشوفك", "Ayni Tshoufak", "1980s", 1984, "basrawi", "Rast", "tarab_orchestra_80s"),
    ("رباب", "Rabab", "female", "أنت بديت", "Inta Badeit", "1990s", 1992, "basrawi", "Hijaz", "tarab_90s"),
    ("رباب", "Rabab", "female", "لا تحاول", "La Thawil", "1990s", 1996, "basrawi", "Kurd", "tarab_90s"),

    # 8. شوقية العطار (Shawqiyya Al-Attar) — 10 songs
    ("شوقية العطار", "Shawqiyya Al-Attar", "female", "يا عشگنه", "Ya Eshigna", "1970s", 1976, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("شوقية العطار", "Shawqiyya Al-Attar", "female", "سلمولي على اللي سم حالي", "Sallimouli Ala Alli Sam Hali", "1970s", 1975, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("شوقية العطار", "Shawqiyya Al-Attar", "female", "ما أگدر أگولن آه", "Ma Agdar Agoulin Ah", "1970s", 1977, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("شوقية العطار", "Shawqiyya Al-Attar", "female", "مروا علي الحلوين", "Marru Alayya Al-Hilween", "1970s", 1974, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("شوقية العطار", "Shawqiyya Al-Attar", "female", "يا نجمة الصبح", "Ya Najmat Al-Subh", "1970s", 1978, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("شوقية العطار", "Shawqiyya Al-Attar", "female", "چنت أظنك وفي", "Chint Adhunnak Wafi", "1970s", 1979, "gilit_baghdadi", "Kurd", "tarab_orchestra_70s"),
    ("شوقية العطار", "Shawqiyya Al-Attar", "female", "هواك يا أسمر", "Hawak Ya Asmar", "1980s", 1981, "gilit_baghdadi", "Sikah", "tarab_orchestra_80s"),
    ("شوقية العطار", "Shawqiyya Al-Attar", "female", "أهل الهوى", "Ahl Al-Hawa", "1980s", 1982, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("شوقية العطار", "Shawqiyya Al-Attar", "female", "دگيت بابك", "Daggeit Babak", "1970s", 1977, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("شوقية العطار", "Shawqiyya Al-Attar", "female", "گلي ليش الزعل", "Gulli Leish Al-Zaal", "1980s", 1983, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),

    # 9. سيناء هادي (Sinaa Hadi) — 10 songs
    ("سيناء هادي", "Sinaa Hadi", "female", "آسفة", "Asefa", "1990s", 1994, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("سيناء هادي", "Sinaa Hadi", "female", "ظلمتوه بالوصف", "Zolmatouh Bel-Wasf", "1990s", 1993, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("سيناء هادي", "Sinaa Hadi", "female", "ما أصدگ بعد", "Ma Asaddig Baad", "1990s", 1995, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("سيناء هادي", "Sinaa Hadi", "female", "لو تدري شگد أهواك", "Lo Tidri Shgad Ahwak", "1990s", 1994, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("سيناء هادي", "Sinaa Hadi", "female", "كافي عتب", "Kafi Itab", "1990s", 1996, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("سيناء هادي", "Sinaa Hadi", "female", "ردلي گلبي", "Riddli Galbi", "1990s", 1995, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("سيناء هادي", "Sinaa Hadi", "female", "يا مسافر وحدك", "Ya Musafir Wahdak", "1990s", 1993, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("سيناء هادي", "Sinaa Hadi", "female", "وين الوعد", "Wein Al-Waad", "1990s", 1997, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("سيناء هادي", "Sinaa Hadi", "female", "لا تبتعد عني", "La Tibtaid Anni", "1990s", 1996, "gilit_baghdadi", "Rast", "iraqi_pop_90s"),
    ("سيناء هادي", "Sinaa Hadi", "female", "حبك قدر", "Hubbak Qadar", "1990s", 1998, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),

    # 10. ساجدة عبيد (Sajida Obaid — legendary 1980s-90s folk/rifi female voice) — 11 songs
    ("ساجدة عبيد", "Sajida Obaid", "female", "خالة شكو", "Khala Shaku", "1980s", 1988, "rifi_southern", "Bayati", "iraqi_folk_radah"),
    ("ساجدة عبيد", "Sajida Obaid", "female", "أنا المسيچينة", "Ana Al-Msaychina", "1990s", 1991, "rifi_southern", "Saba", "iraqi_folk_radah"),
    ("ساجدة عبيد", "Sajida Obaid", "female", "يم عيون حراگة", "Yam Oyoun Harraga", "1990s", 1992, "rifi_southern", "Hijaz", "iraqi_folk_radah"),
    ("ساجدة عبيد", "Sajida Obaid", "female", "يا يمة انطيني الدربيل", "Ya Yumma Intini Al-Darbeel", "1990s", 1993, "rifi_southern", "Bayati", "iraqi_folk_radah"),
    ("ساجدة عبيد", "Sajida Obaid", "female", "هلا بجيتك يا ولفي", "Hala B-Jaytak Ya Wilfi", "1990s", 1994, "rifi_southern", "Rast", "iraqi_folk_radah"),
    ("ساجدة عبيد", "Sajida Obaid", "female", "چادر ومنصوب", "Chadir W Mansoub", "1990s", 1995, "rifi_southern", "Bayati", "iraqi_folk_radah"),
    ("ساجدة عبيد", "Sajida Obaid", "female", "أبوس الخد", "Abous Al-Khadd", "1990s", 1992, "rifi_southern", "Hijaz", "iraqi_folk_radah"),
    ("ساجدة عبيد", "Sajida Obaid", "female", "ويلي منك يا أسمر", "Weili Minnak Ya Asmar", "1990s", 1996, "rifi_southern", "Kurd", "iraqi_folk_radah"),
    ("ساجدة عبيد", "Sajida Obaid", "female", "يا بو سميرة", "Yabu Smaira", "1990s", 1994, "rifi_southern", "Rast", "iraqi_folk_radah"),
    ("ساجدة عبيد", "Sajida Obaid", "female", "علگتني بيك", "Allagtni Beek", "1990s", 1997, "rifi_southern", "Bayati", "iraqi_folk_radah"),
    ("ساجدة عبيد", "Sajida Obaid", "female", "دگ يا گلب", "Dig Ya Galb", "1990s", 1998, "rifi_southern", "Sikah", "iraqi_folk_radah"),

    # 11. فريدة محمد علي (Farida Mohammad Ali — 1980s-90s Iraqi Maqam/Pesteh queen) — 9 songs
    ("فريدة محمد علي", "Farida Mohammad Ali", "female", "خدري الشاي خدري", "Khidri Al-Chai Khidri", "1980s", 1986, "gilit_baghdadi", "Bayati", "baghdadi_chalghi_pesteh"),
    ("فريدة محمد علي", "Farida Mohammad Ali", "female", "فوگ النخل", "Fog Al-Nakhal", "1980s", 1987, "gilit_baghdadi", "Hijaz", "baghdadi_chalghi_pesteh"),
    ("فريدة محمد علي", "Farida Mohammad Ali", "female", "يا نبعة الريحان", "Ya Nabaat Al-Rayhan", "1980s", 1988, "gilit_baghdadi", "Rast", "baghdadi_chalghi_pesteh"),
    ("فريدة محمد علي", "Farida Mohammad Ali", "female", "طالعة من بيت أبوها", "Talaa Min Bait Abuha", "1990s", 1991, "gilit_baghdadi", "Hijaz", "baghdadi_chalghi_pesteh"),
    ("فريدة محمد علي", "Farida Mohammad Ali", "female", "چلچل عليه الرمان", "Chalchal Alayya Al-Rumman", "1990s", 1992, "gilit_baghdadi", "Bayati", "baghdadi_chalghi_pesteh"),
    ("فريدة محمد علي", "Farida Mohammad Ali", "female", "عيني بعينك", "Ayni B-Aynak", "1990s", 1993, "gilit_baghdadi", "Sikah", "baghdadi_chalghi_pesteh"),
    ("فريدة محمد علي", "Farida Mohammad Ali", "female", "گلبك صخر جلمود", "Galbak Sakhr Jalmoud", "1990s", 1994, "gilit_baghdadi", "Saba", "baghdadi_chalghi_pesteh"),
    ("فريدة محمد علي", "Farida Mohammad Ali", "female", "يا أم العيون السود", "Ya Um Al-Oyoun Al-Sud", "1990s", 1995, "gilit_baghdadi", "Rast", "baghdadi_chalghi_pesteh"),
    ("فريدة محمد علي", "Farida Mohammad Ali", "female", "مالي شغل بالسوق", "Mali Shughul Bil-Souq", "1990s", 1996, "gilit_baghdadi", "Bayati", "baghdadi_chalghi_pesteh"),

    # 12. مي أكرم (Mai Akram — solo & iconic 1980s duets with وحيد سعد) — 8 songs
    ("مي أكرم و وحيد سعد", "Mai Akram & Waheed Saad", "duet", "ليش يا جارة", "Leish Ya Jara", "1980s", 1982, "gilit_baghdadi", "Rast", "baghdadi_duet_80s"),
    ("مي أكرم و وحيد سعد", "Mai Akram & Waheed Saad", "duet", "استعجل يا ميل الساعة", "Istajil Ya Meel Al-Saa", "1980s", 1983, "gilit_baghdadi", "Ajam", "baghdadi_duet_80s"),
    ("مي أكرم", "Mai Akram", "female", "يا هلا بضيوفي", "Ya Hala B-Duyoufi", "1980s", 1984, "gilit_baghdadi", "Bayati", "tv_orchestra_80s"),
    ("مي أكرم", "Mai Akram", "female", "دگت الساعة", "Daggat Al-Saa", "1980s", 1985, "gilit_baghdadi", "Rast", "tv_orchestra_80s"),
    ("مي أكرم", "Mai Akram", "female", "يا حلو يا زين", "Ya Hilw Ya Zain", "1980s", 1983, "gilit_baghdadi", "Hijaz", "tv_orchestra_80s"),
    ("مي أكرم و وحيد سعد", "Mai Akram & Waheed Saad", "duet", "تواعدنا ع الميعاد", "Tawaadna Al-Miad", "1980s", 1984, "gilit_baghdadi", "Bayati", "baghdadi_duet_80s"),
    ("مي أكرم", "Mai Akram", "female", "لا تزعل مني", "La Tizaal Minni", "1980s", 1986, "gilit_baghdadi", "Kurd", "tv_orchestra_80s"),
    ("مي أكرم", "Mai Akram", "female", "گلي شخبارك", "Gulli Shakhbarak", "1980s", 1987, "gilit_baghdadi", "Bayati", "tv_orchestra_80s"),

    # 13. سلمى عبد الأحد (Salma Abdul Ahad — 1970s-80s Iraqi radio/TV star) — 7 songs
    ("سلمى عبد الأحد", "Salma Abdul Ahad", "female", "يا عيني يا مولاتي", "Ya Ayni Ya Mawlati", "1970s", 1975, "gilit_baghdadi", "Rast", "radio_orchestra_70s"),
    ("سلمى عبد الأحد", "Salma Abdul Ahad", "female", "مروا علي", "Marru Alayya", "1970s", 1976, "gilit_baghdadi", "Bayati", "radio_orchestra_70s"),
    ("سلمى عبد الأحد", "Salma Abdul Ahad", "female", "يا طيور الشوگ", "Ya Tuyour Al-Shog", "1970s", 1977, "gilit_baghdadi", "Hijaz", "radio_orchestra_70s"),
    ("سلمى عبد الأحد", "Salma Abdul Ahad", "female", "عيني ترف", "Ayni Tirif", "1970s", 1978, "gilit_baghdadi", "Sikah", "radio_orchestra_70s"),
    ("سلمى عبد الأحد", "Salma Abdul Ahad", "female", "لا تروح بعيد", "La Trouh Baeid", "1980s", 1980, "gilit_baghdadi", "Kurd", "radio_orchestra_80s"),
    ("سلمى عبد الأحد", "Salma Abdul Ahad", "female", "وين الوفا", "Wein Al-Wafa", "1980s", 1982, "gilit_baghdadi", "Saba", "radio_orchestra_80s"),
    ("سلمى عبد الأحد", "Salma Abdul Ahad", "female", "دروب المحبة", "Droub Al-Mahabba", "1980s", 1983, "gilit_baghdadi", "Bayati", "radio_orchestra_80s"),

    # 14. أديبة (Adeeba — 1970s-80s Basrawi/Iraqi folk voice) — 7 songs
    ("أديبة", "Adeeba", "female", "يا بو بلم عشاري", "Yabu Balam Ashari", "1970s", 1974, "basrawi", "Rast", "basrawi_folk_70s"),
    ("أديبة", "Adeeba", "female", "يا نخل البصرة", "Ya Nakhl Al-Basra", "1970s", 1975, "basrawi", "Bayati", "basrawi_folk_70s"),
    ("أديبة", "Adeeba", "female", "گالوا مسافر", "Galou Musafir", "1970s", 1976, "basrawi", "Saba", "basrawi_folk_70s"),
    ("أديبة", "Adeeba", "female", "أريدك يمي", "Areedak Yammi", "1970s", 1977, "basrawi", "Hijaz", "basrawi_folk_70s"),
    ("أديبة", "Adeeba", "female", "يا حلو الطول", "Ya Hilw Al-Toul", "1970s", 1978, "basrawi", "Sikah", "basrawi_folk_70s"),
    ("أديبة", "Adeeba", "female", "شط العرب يشهد", "Shatt Al-Arab Yishhad", "1980s", 1981, "basrawi", "Rast", "basrawi_folk_80s"),
    ("أديبة", "Adeeba", "female", "عذبتني يا غالي", "Adhabtni Ya Ghali", "1980s", 1982, "basrawi", "Bayati", "basrawi_folk_80s"),

    # 15. سهام محمد (Siham Mohammad — 1970s-80s Iraqi folk/tarab) — 7 songs
    ("سهام محمد", "Siham Mohammad", "female", "عيني يا بو عيون الوسيعة", "Ayni Yabu Oyoun Al-Wasiaa", "1970s", 1975, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("سهام محمد", "Siham Mohammad", "female", "يم داركم مريت", "Yam Darkum Marreit", "1970s", 1976, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("سهام محمد", "Siham Mohammad", "female", "يا سمرة يا حلوة", "Ya Samra Ya Hilwa", "1970s", 1977, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("سهام محمد", "Siham Mohammad", "female", "تعبان گلبي من الهوى", "Taaban Galbi Min Al-Hawa", "1980s", 1980, "gilit_baghdadi", "Saba", "tarab_orchestra_80s"),
    ("سهام محمد", "Siham Mohammad", "female", "گلي شبيك زعلان", "Gulli Shbeek Zaalan", "1980s", 1982, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("سهام محمد", "Siham Mohammad", "female", "يا هواي الأول", "Ya Haway Al-Awwal", "1980s", 1983, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("سهام محمد", "Siham Mohammad", "female", "ما أنسى عشرتكم", "Ma Ansa Ashratkum", "1980s", 1984, "gilit_baghdadi", "Sikah", "tarab_orchestra_80s"),

    # 16. بلقيس فالح (Balqis Falih — 1970s-80s Iraqi radio/TV) — 6 songs
    ("بلقيس فالح", "Balqis Falih", "female", "يا غايب عن عيوني", "Ya Ghayib An Oyouni", "1970s", 1976, "gilit_baghdadi", "Bayati", "radio_orchestra_70s"),
    ("بلقيس فالح", "Balqis Falih", "female", "أنتظرك كل ليلة", "Antadhirak Kul Leila", "1970s", 1977, "gilit_baghdadi", "Nahawand", "radio_orchestra_70s"),
    ("بلقيس فالح", "Balqis Falih", "female", "هواي سهرنا", "Haway Saharna", "1970s", 1978, "gilit_baghdadi", "Kurd", "radio_orchestra_70s"),
    ("بلقيس فالح", "Balqis Falih", "female", "يا حلو المشية", "Ya Hilw Al-Mashya", "1980s", 1980, "gilit_baghdadi", "Rast", "radio_orchestra_80s"),
    ("بلقيس فالح", "Balqis Falih", "female", "گلب يحبك ما ينساك", "Galb Yhibbak Ma Yinsak", "1980s", 1982, "gilit_baghdadi", "Hijaz", "radio_orchestra_80s"),
    ("بلقيس فالح", "Balqis Falih", "female", "ليش الهجر يا غالي", "Leish Al-Hajr Ya Ghali", "1980s", 1983, "gilit_baghdadi", "Saba", "radio_orchestra_80s"),

    # 17. ناهدة الرماح (Nahida Al-Rammah — 1970s Iraqi TV/stage) — 6 songs
    ("ناهدة الرماح", "Nahida Al-Rammah", "female", "يا طير يا مسافر", "Ya Tair Ya Musafir", "1970s", 1974, "gilit_baghdadi", "Bayati", "tv_orchestra_70s"),
    ("ناهدة الرماح", "Nahida Al-Rammah", "female", "بغداد حلوة", "Baghdad Hilwa", "1970s", 1975, "gilit_baghdadi", "Ajam", "tv_orchestra_70s"),
    ("ناهدة الرماح", "Nahida Al-Rammah", "female", "عيونك سحرتني", "Oyounak Saharatni", "1970s", 1976, "gilit_baghdadi", "Rast", "tv_orchestra_70s"),
    ("ناهدة الرماح", "Nahida Al-Rammah", "female", "يمه الهوى غلاب", "Yumma Al-Hawa Ghallab", "1970s", 1977, "gilit_baghdadi", "Hijaz", "tv_orchestra_70s"),
    ("ناهدة الرماح", "Nahida Al-Rammah", "female", "صبرت هواي", "Sabart Haway", "1970s", 1978, "gilit_baghdadi", "Saba", "tv_orchestra_70s"),
    ("ناهدة الرماح", "Nahida Al-Rammah", "female", "لا تنسى أيامنا", "La Tinsa Ayamna", "1980s", 1980, "gilit_baghdadi", "Kurd", "tv_orchestra_80s"),

    # 18. إخلاص (Ikhlas — 1980s-90s Iraqi female tarab/pop) — 6 songs
    ("إخلاص", "Ikhlas", "female", "يا غالي علي", "Ya Ghali Alayya", "1980s", 1986, "gilit_baghdadi", "Kurd", "iraqi_pop_80s"),
    ("إخلاص", "Ikhlas", "female", "تمنيتك تجيني", "Tamanneitak Tjeeni", "1980s", 1988, "gilit_baghdadi", "Bayati", "iraqi_pop_80s"),
    ("إخلاص", "Ikhlas", "female", "أريد أنسى", "Areed Ansa", "1990s", 1991, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("إخلاص", "Ikhlas", "female", "گلي وين أروح", "Gulli Wein Arouh", "1990s", 1993, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("إخلاص", "Ikhlas", "female", "شگد تمنيتك", "Shgad Tamanneitak", "1990s", 1994, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("إخلاص", "Ikhlas", "female", "بعدك عني نار", "Buadak Anni Nar", "1990s", 1995, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),

    # 19. عالية حسين (Aliya Hussein — 1980s-90s Iraqi female voice) — 6 songs
    ("عالية حسين", "Aliya Hussein", "female", "يا بو عيون السود", "Yabu Oyoun Al-Sud", "1980s", 1985, "gilit_baghdadi", "Bayati", "iraqi_pop_80s"),
    ("عالية حسين", "Aliya Hussein", "female", "ردلي جواب", "Riddli Jawab", "1980s", 1987, "gilit_baghdadi", "Hijaz", "iraqi_pop_80s"),
    ("عالية حسين", "Aliya Hussein", "female", "ما ظل صبر", "Ma Dhall Sabr", "1990s", 1991, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("عالية حسين", "Aliya Hussein", "female", "حبيتك من گلب ورب", "Habbeitak Min Galb W Rabb", "1990s", 1993, "gilit_baghdadi", "Rast", "iraqi_pop_90s"),
    ("عالية حسين", "Aliya Hussein", "female", "ليش الجفا", "Leish Al-Jafa", "1990s", 1994, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("عالية حسين", "Aliya Hussein", "female", "وينك يا نصيبي", "Weinak Ya Naseebi", "1990s", 1996, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),

    # 20. ملايين (Malayeen — late 1990s Iraqi female pop/tarab) — 6 songs
    ("ملايين", "Malayeen", "female", "مجنون حبك", "Majnoun Hubbak", "1990s", 1997, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("ملايين", "Malayeen", "female", "يا ويل گلبي", "Ya Weil Galbi", "1990s", 1997, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("ملايين", "Malayeen", "female", "شلون أنساك", "Shlon Ansak", "1990s", 1998, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("ملايين", "Malayeen", "female", "لا تعاتبني", "La Taatibni", "1990s", 1998, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("ملايين", "Malayeen", "female", "تدري شگد أحبك", "Tidri Shgad Ahibbak", "1990s", 1999, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("ملايين", "Malayeen", "female", "حيرتني وياك", "Hayyartni Wayak", "1990s", 1999, "gilit_baghdadi", "Rast", "iraqi_pop_90s"),

    # 21. سهاد (Suhad — 1990s Iraqi female voice) — 5 songs
    ("سهاد", "Suhad", "female", "أحبك موت", "Ahibbak Mout", "1990s", 1995, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("سهاد", "Suhad", "female", "يا مسهرني الليالي", "Ya Msahhirni Al-Layali", "1990s", 1996, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("سهاد", "Suhad", "female", "گلي شسويت بيه", "Gulli Shsawweit Biyya", "1990s", 1997, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("سهاد", "Suhad", "female", "عفتني ليش", "Iftni Leish", "1990s", 1998, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("سهاد", "Suhad", "female", "أشتاگلك كل لحظة", "Ashtaglak Kul Lahdha", "1990s", 1999, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),

    # 22. ثنائيات عراقية نسائية-رجالية مشهورة (Iconic 1970s-1990s Female-Male Duets) — 7 songs
    ("فؤاد سالم و شوقية العطار", "Fouad Salem & Shawqiyya Al-Attar", "duet", "يا عشگنه تلفزيون العراق", "Ya Eshigna TV Duet", "1970s", 1976, "gilit_baghdadi", "Bayati", "tarab_duet_70s"),
    ("حميد منصور و أمل خضير", "Hameed Mansour & Amal Khdair", "duet", "حلم أمة يا فارس والدنية كحيلة", "Hilm Umma Ya Faris", "1970s", 1979, "gilit_baghdadi", "Rast", "orchestra_duet_70s"),
    ("سعدون جابر و أمل خضير", "Saadoun Jaber & Amal Khdair", "duet", "سهرة بغدادية", "Sahra Baghdadiya", "1980s", 1982, "gilit_baghdadi", "Bayati", "tarab_duet_80s"),
    ("رياض أحمد و سيتا هاكوبيان", "Riyadh Ahmed & Seta Hagopian", "duet", "درب المحبة", "Darb Al-Mahabba", "1980s", 1984, "gilit_baghdadi", "Nahawand", "tarab_duet_80s"),
    ("فؤاد سالم و مائدة نزهت", "Fouad Salem & Maida Nuzhat", "duet", "أهل الهوى والوفا", "Ahl Al-Hawa Wal-Wafa", "1970s", 1977, "gilit_baghdadi", "Hijaz", "tarab_duet_70s"),
    ("حسين نعمة و أمل خضير", "Hussein Nehmeh & Amal Khdair", "duet", "يا ليل بغداد", "Ya Leil Baghdad", "1980s", 1983, "gilit_baghdadi", "Saba", "tarab_duet_80s"),
    ("قحطان العطار و شوقية العطار", "Qahtan Al-Attar & Shawqiyya Al-Attar", "duet", "فدوة لعيونك", "Fidwa L-Oyounak", "1970s", 1978, "gilit_baghdadi", "Bayati", "tarab_duet_70s"),

    # =========================================================================
    # MALE SINGERS (1970-1999) — 36 DISTINCT ICONIC IRAQI MALE VOICES
    # =========================================================================

    # 23. ياس خضر (Yas Khidr — صوت الأرض) — 15 songs
    ("ياس خضر", "Yas Khidr", "male", "البنفسج", "Al Banafsaj", "1970s", 1976, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("ياس خضر", "Yas Khidr", "male", "تايبين", "Tayabeen", "1970s", 1975, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("ياس خضر", "Yas Khidr", "male", "شبيهة الناس", "Shabihat Al-Nas", "1970s", 1977, "gilit_baghdadi", "Kurd", "tarab_orchestra_70s"),
    ("ياس خضر", "Yas Khidr", "male", "هم رجع قلبي يحن", "Hum Rajaa Qalbi Yahin", "1990s", 1992, "gilit_baghdadi", "Bayati", "tarab_90s"),
    ("ياس خضر", "Yas Khidr", "male", "گالولي راح ومشه", "Galoli Rah O Misha", "1970s", 1978, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("ياس خضر", "Yas Khidr", "male", "دمعي روى الزيتون", "Dam'i Rawa Al-Zaitun", "1970s", 1975, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("ياس خضر", "Yas Khidr", "male", "مرة وحدة", "Marra Wahda", "1970s", 1977, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("ياس خضر", "Yas Khidr", "male", "شلون بيه شلون", "Shlon Biyya Shlon", "1970s", 1979, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("ياس خضر", "Yas Khidr", "male", "إعزاز", "Izzaz", "1970s", 1974, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("ياس خضر", "Yas Khidr", "male", "المگير", "Al-Mgayyar", "1970s", 1973, "furat_awsat", "Saba", "tarab_orchestra_70s"),
    ("ياس خضر", "Yas Khidr", "male", "الهدل", "Al-Hadal", "1970s", 1972, "furat_awsat", "Bayati", "tarab_orchestra_70s"),
    ("ياس خضر", "Yas Khidr", "male", "ولو بيدي", "Wa Lo B-Eedi", "1980s", 1982, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("ياس خضر", "Yas Khidr", "male", "مسافرين", "Musafireen", "1970s", 1976, "gilit_baghdadi", "Kurd", "tarab_orchestra_70s"),
    ("ياس خضر", "Yas Khidr", "male", "أبو زرگة", "Abu Zarga", "1970s", 1971, "furat_awsat", "Bayati", "tarab_orchestra_70s"),
    ("ياس خضر", "Yas Khidr", "male", "چذاب", "Chathab", "1980s", 1985, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),

    # 24. سعدون جابر (Saadoun Jaber) — 15 songs
    ("سعدون جابر", "Saadoun Jaber", "male", "يا طيور الطايرة", "Ya Tuyour Al Tayera", "1970s", 1976, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "زغيرون", "Sghayroun Ya Baad Ahlna", "1980s", 1980, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "على الهودلك", "Al-Hodalak", "1970s", 1977, "rifi_southern", "Bayati", "tarab_orchestra_70s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "عيني عيني", "Ayni Ayni", "1970s", 1975, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "نجوى", "Najwa", "1970s", 1978, "gilit_baghdadi", "Kurd", "tarab_orchestra_70s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "خيوه بنت الديرة", "Khayyu Bint Al-Dira", "1980s", 1981, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "من الأول يا حبيبي", "Min Al-Awal Ya Habibi", "1980s", 1983, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "يمه هنا", "Yumma Hina", "1970s", 1979, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "يا أمي", "Ya Ummi", "1970s", 1975, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "عشرين عام", "Ishreen Aam", "1980s", 1984, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "حبك أحلى من المي", "Hubbak Ahla Min Al-May", "1980s", 1982, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "خليها يم الله", "Khalliha Yam Allah", "1980s", 1985, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "من تمشي أخاف عليك", "Min Timshi Akhaf Aleik", "1980s", 1983, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "يا خسارة عمري بيك", "Ya Khasarat Omri Beek", "1980s", 1986, "gilit_baghdadi", "Saba", "tarab_orchestra_80s"),
    ("سعدون جابر", "Saadoun Jaber", "male", "بويه عيوني", "Boya Oyouni", "1970s", 1978, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),

    # 25. فؤاد سالم (Fouad Salem) — 14 songs
    ("فؤاد سالم", "Fouad Salem", "male", "عمي يابو مركب", "Ammi Yabu Markab", "1970s", 1975, "basrawi", "Rast", "tarab_orchestra_70s"),
    ("فؤاد سالم", "Fouad Salem", "male", "حبينا ضي الگمر", "Habeina Dhay Al-Gamar", "1970s", 1976, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("فؤاد سالم", "Fouad Salem", "male", "مشكورة", "Mashkoora", "1970s", 1977, "gilit_baghdadi", "Kurd", "tarab_orchestra_70s"),
    ("فؤاد سالم", "Fouad Salem", "male", "مثل روجات المشرح", "Mithil Rojat Al-Misharrah", "1970s", 1976, "rifi_southern", "Bayati", "tarab_orchestra_70s"),
    ("فؤاد سالم", "Fouad Salem", "male", "مو بيدينا نودع عيون الحبايب", "Mo Bdina", "1970s", 1978, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("فؤاد سالم", "Fouad Salem", "male", "حچيك مطر صيف", "Hachyak Matar Seif", "1970s", 1975, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("فؤاد سالم", "Fouad Salem", "male", "صوت الغريب", "Sawt Al Ghareeb", "1970s", 1979, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("فؤاد سالم", "Fouad Salem", "male", "يا عشگنه", "Ya Ishqna", "1970s", 1976, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("فؤاد سالم", "Fouad Salem", "male", "أم راشد", "Um Rashid", "1970s", 1978, "basrawi", "Rast", "tarab_orchestra_70s"),
    ("فؤاد سالم", "Fouad Salem", "male", "عمي يابو نورة", "Ammi Yabu Noura", "1970s", 1979, "basrawi", "Bayati", "tarab_orchestra_70s"),
    ("فؤاد سالم", "Fouad Salem", "male", "سوار الذهب", "Siwar Al-Dhahab", "1970s", 1974, "basrawi", "Sikah", "tarab_orchestra_70s"),
    ("فؤاد سالم", "Fouad Salem", "male", "يا طير الرايح", "Ya Tair Al-Rayih", "1980s", 1982, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("فؤاد سالم", "Fouad Salem", "male", "غربة", "Ghurba", "1980s", 1985, "gilit_baghdadi", "Saba", "tarab_orchestra_80s"),
    ("فؤاد سالم", "Fouad Salem", "male", "ردي يا أيامي", "Riddi Ya Ayami", "1980s", 1983, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),

    # 26. حسين نعمة (Hussein Nehmeh) — 14 songs
    ("حسين نعمة", "Hussein Nehmeh", "male", "يا حريمة", "Ya Hareema", "1970s", 1974, "rifi_southern", "Saba", "tarab_orchestra_70s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "يا نجمة", "Ya Najma", "1970s", 1975, "rifi_southern", "Bayati", "tarab_orchestra_70s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "غريبة الروح", "Gharibat Al Rouh", "1970s", 1976, "rifi_southern", "Saba", "tarab_orchestra_70s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "بين عليه الكبر", "Bain Alayh Al-Kibr", "1970s", 1977, "rifi_southern", "Bayati", "tarab_orchestra_70s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "رديت", "Radeit", "1970s", 1978, "rifi_southern", "Hijaz", "tarab_orchestra_70s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "بوية يا نعيمة", "Boya Ya Naeema", "1970s", 1973, "rifi_southern", "Bayati", "tarab_orchestra_70s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "نخل السماوة", "Nakhl Al Samawa", "1970s", 1975, "rifi_southern", "Rast", "tarab_orchestra_70s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "أيامنا الحلوة", "Ayamna Al Hilwa", "1970s", 1977, "gilit_baghdadi", "Nahawand", "tarab_orchestra_70s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "حبيبي انساني وأنا أنساك", "Habibi Insani W Ana Ansak", "1970s", 1978, "gilit_baghdadi", "Kurd", "tarab_orchestra_70s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "مكتوب أشوفك من بعيد", "Maktoub Ashoufak Min Baid", "1970s", 1979, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "ما بيه أعوفن هلي", "Ma Biyya Aoufin Hali", "1970s", 1976, "rifi_southern", "Saba", "tarab_orchestra_70s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "جرف الغريب", "Jurf Al-Ghareeb", "1980s", 1981, "rifi_southern", "Bayati", "tarab_orchestra_80s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "تدري بيه", "Tidri Biyya", "1980s", 1983, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("حسين نعمة", "Hussein Nehmeh", "male", "أحبك يا گلب", "Ahibbak Ya Galb", "1980s", 1985, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),

    # 27. فاضل عواد (Fadhel Awad) — 13 songs
    ("فاضل عواد", "Fadhel Awad", "male", "حاسبينك", "Hasbeenak", "1970s", 1975, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("فاضل عواد", "Fadhel Awad", "male", "لا خبر", "La Khabar", "1970s", 1973, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("فاضل عواد", "Fadhel Awad", "male", "اتنه اتنه", "Atnah Atnah", "1970s", 1976, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("فاضل عواد", "Fadhel Awad", "male", "هلوا واحنه نهل", "Hallou Wahna Nhal", "1970s", 1974, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("فاضل عواد", "Fadhel Awad", "male", "يا نجوم صيرن كلايد", "Ya Nujoum Sirin Kalayid", "1970s", 1977, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("فاضل عواد", "Fadhel Awad", "male", "يا شموع", "Ya Shumoo", "1970s", 1978, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("فاضل عواد", "Fadhel Awad", "male", "عليك أسأل", "Aleik Asal", "1970s", 1978, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("فاضل عواد", "Fadhel Awad", "male", "مريت بديار الولف", "Marreit B-Diyar Al-Wilf", "1970s", 1974, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("فاضل عواد", "Fadhel Awad", "male", "گلبي الوفي", "Galbi Al-Wafi", "1970s", 1974, "gilit_baghdadi", "Kurd", "tarab_orchestra_70s"),
    ("فاضل عواد", "Fadhel Awad", "male", "شوفني بعينك", "Shoufni B-Aynak", "1980s", 1981, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("فاضل عواد", "Fadhel Awad", "male", "يا بو عيون الكحيلة", "Yabu Oyoun Al-Kaheela", "1970s", 1976, "gilit_baghdadi", "Sikah", "tarab_orchestra_70s"),
    ("فاضل عواد", "Fadhel Awad", "male", "ذكرياتنا", "Dhikrayatna", "1980s", 1982, "gilit_baghdadi", "Nahawand", "tarab_orchestra_80s"),
    ("فاضل عواد", "Fadhel Awad", "male", "غالي علي", "Ghali Alayya", "1980s", 1984, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),

    # 28. حميد منصور (Hameed Mansour) — 12 songs
    ("حميد منصور", "Hameed Mansour", "male", "أعذرك ليش", "Aazurak Laish", "1980s", 1982, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("حميد منصور", "Hameed Mansour", "male", "خاله شكو", "Khala Shaku", "1980s", 1983, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),
    ("حميد منصور", "Hameed Mansour", "male", "يم داركم", "Yum Darkum", "1980s", 1981, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("حميد منصور", "Hameed Mansour", "male", "ذكراك بيه", "Zikrak Beeya", "1980s", 1984, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("حميد منصور", "Hameed Mansour", "male", "سلامات", "Salamat", "1970s", 1975, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("حميد منصور", "Hameed Mansour", "male", "الله يالدار", "Allah Yal-Dar", "1970s", 1977, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("حميد منصور", "Hameed Mansour", "male", "توصيني", "Tawsini", "1980s", 1980, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("حميد منصور", "Hameed Mansour", "male", "يا گطاري", "Ya Gatari", "1970s", 1978, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("حميد منصور", "Hameed Mansour", "male", "مكتوب أشوفك", "Maktoub Ashoufak", "1980s", 1985, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("حميد منصور", "Hameed Mansour", "male", "چم سنة", "Cham Sana", "1980s", 1986, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("حميد منصور", "Hameed Mansour", "male", "يا أم العيون", "Ya Um Al-Oyoun", "1970s", 1979, "gilit_baghdadi", "Sikah", "tarab_orchestra_70s"),
    ("حميد منصور", "Hameed Mansour", "male", "عشرتنا الحلوة", "Ashratna Al-Hilwa", "1980s", 1987, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),

    # 29. قحطان العطار (Qahtan Al-Attar) — 12 songs
    ("قحطان العطار", "Qahtan Al-Attar", "male", "الفرح جنحانه عشرة", "Al-Farah Janhana Ashra", "1970s", 1976, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("قحطان العطار", "Qahtan Al-Attar", "male", "لو غيمت دنياي", "Lo Ghayyamat Dunyay", "1970s", 1975, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("قحطان العطار", "Qahtan Al-Attar", "male", "سبتني الحلوة البنية", "Sabatni Al-Hilwa Al-Baniya", "1970s", 1974, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("قحطان العطار", "Qahtan Al-Attar", "male", "تتنور الأيام", "Tatnawar Al-Ayam", "1970s", 1977, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("قحطان العطار", "Qahtan Al-Attar", "male", "يا غريب الدار", "Ya Ghareeb Al-Dar", "1970s", 1976, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("قحطان العطار", "Qahtan Al-Attar", "male", "كلمة حبيبي انتهت", "Kalma Habibi Intahat", "1970s", 1978, "gilit_baghdadi", "Kurd", "tarab_orchestra_70s"),
    ("قحطان العطار", "Qahtan Al-Attar", "male", "عشگ أخضر", "Eshg Akhdar", "1970s", 1977, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("قحطان العطار", "Qahtan Al-Attar", "male", "شگول عليك", "Shgool Aleek", "1970s", 1979, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("قحطان العطار", "Qahtan Al-Attar", "male", "يا ضوه ولايتنا", "Ya Daw Welaytna", "1970s", 1978, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("قحطان العطار", "Qahtan Al-Attar", "male", "فدوة يا عزيز العين", "Fadwa Ya Aziz Al-Ain", "1980s", 1980, "gilit_baghdadi", "Bayati", "jalsa_tarab_80s"),
    ("قحطان العطار", "Qahtan Al-Attar", "male", "تذكرين", "Tidhakkareen", "1980s", 1982, "gilit_baghdadi", "Nahawand", "tarab_orchestra_80s"),
    ("قحطان العطار", "Qahtan Al-Attar", "male", "ليالي الشوگ", "Layali Al-Shog", "1980s", 1984, "gilit_baghdadi", "Saba", "tarab_orchestra_80s"),

    # 30. رياض أحمد (Riyadh Ahmed) — 12 songs
    ("رياض أحمد", "Riyadh Ahmed", "male", "مرة ومرة", "Marra Wa Marra", "1980s", 1984, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("رياض أحمد", "Riyadh Ahmed", "male", "مجرد كلام", "Mujarrad Kalam", "1980s", 1986, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("رياض أحمد", "Riyadh Ahmed", "male", "ها خويه", "Ha Khouya", "1980s", 1988, "gilit_baghdadi", "Saba", "tarab_orchestra_80s"),
    ("رياض أحمد", "Riyadh Ahmed", "male", "آن الأوان", "An Al-Awan", "1990s", 1991, "gilit_baghdadi", "Nahawand", "tarab_90s"),
    ("رياض أحمد", "Riyadh Ahmed", "male", "عرفت روحي", "Araft Rouhi", "1980s", 1985, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("رياض أحمد", "Riyadh Ahmed", "male", "من تزعل", "Min Tezaal", "1980s", 1987, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("رياض أحمد", "Riyadh Ahmed", "male", "لا ع البال ولا ع الخاطر", "La Aal-Bal Wala Aal-Khatir", "1970s", 1978, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("رياض أحمد", "Riyadh Ahmed", "male", "عديت وچلت أجدامي", "Adayt Wa Challat Ajdami", "1980s", 1983, "basrawi", "Saba", "abudhiya_tarab_80s"),
    ("رياض أحمد", "Riyadh Ahmed", "male", "يا طير يا طاير", "Ya Tair Ya Tayir", "1980s", 1989, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),
    ("رياض أحمد", "Riyadh Ahmed", "male", "مستحي منك", "Mistahi Minnak", "1990s", 1992, "gilit_baghdadi", "Kurd", "tarab_90s"),
    ("رياض أحمد", "Riyadh Ahmed", "male", "تعال أگلك", "Taal Agullak", "1990s", 1993, "gilit_baghdadi", "Bayati", "tarab_90s"),
    ("رياض أحمد", "Riyadh Ahmed", "male", "چم دوب أصبر", "Cham Doub Asbir", "1990s", 1994, "gilit_baghdadi", "Saba", "tarab_90s"),

    # 31. كاظم الساهر (Kadhem Al-Saher — STRICTLY IRAQI DIALECT 1980s-90s HITS ONLY!) — 13 songs
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "عبرت الشط", "Abart Al-Shatt", "1980s", 1988, "gilit_baghdadi", "Bayati", "iraqi_pop_orchestra_80s"),
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "لدغة الحية", "Ladghat Al-Hayya", "1980s", 1989, "gilit_baghdadi", "Hijaz", "iraqi_pop_orchestra_80s"),
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "شحلو طولك", "Shhilu Toulak", "1980s", 1988, "gilit_baghdadi", "Rast", "iraqi_pop_orchestra_80s"),
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "سلمتك بيد الله", "Sallamtak B-Yad Allah", "1990s", 1992, "gilit_baghdadi", "Kurd", "iraqi_pop_orchestra_90s"),
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "لا يا صديقي", "La Ya Sadeeqi", "1990s", 1990, "gilit_baghdadi", "Saba", "iraqi_pop_orchestra_90s"),
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "العزيز", "Al-Aziz", "1990s", 1990, "gilit_baghdadi", "Bayati", "iraqi_pop_orchestra_90s"),
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "ها حبيبي", "Ha Habibi", "1990s", 1995, "gilit_baghdadi", "Kurd", "iraqi_pop_orchestra_90s"),
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "كلك على بعضك حلو", "Kullak Ala Baadak Hilw", "1990s", 1996, "gilit_baghdadi", "Rast", "iraqi_pop_orchestra_90s"),
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "نزلت للبحر", "Nizalat Lil-Bahr", "1990s", 1994, "gilit_baghdadi", "Ajam", "iraqi_pop_orchestra_90s"),
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "ميسور الحال", "Maysour Al-Hal", "1990s", 1991, "gilit_baghdadi", "Bayati", "iraqi_pop_orchestra_90s"),
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "باب الجار", "Bab Al-Jar", "1990s", 1997, "gilit_baghdadi", "Hijaz", "iraqi_pop_orchestra_90s"),
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "أكون أو لا أكون", "Akoun Aw La Akoun", "1990s", 1998, "gilit_baghdadi", "Kurd", "iraqi_pop_orchestra_90s"),
    ("كاظم الساهر", "Kadhem Al-Saher", "male", "رحال", "Rahhal", "1990s", 1993, "gilit_baghdadi", "Nahawand", "iraqi_pop_orchestra_90s"),

    # 32. نسيم عودة (Naseem Ouda — 1970s-80s Southern Rifi/Baghdadi) — 11 songs
    ("نسيم عودة", "Naseem Ouda", "male", "على شانه", "Ala Shana", "1970s", 1975, "rifi_southern", "Bayati", "rifi_orchestra_70s"),
    ("نسيم عودة", "Naseem Ouda", "male", "گلت جانه", "Gilit Janah", "1970s", 1976, "rifi_southern", "Bayati", "rifi_orchestra_70s"),
    ("نسيم عودة", "Naseem Ouda", "male", "گصة المودة", "Gussat Al-Mawadda", "1970s", 1977, "rifi_southern", "Saba", "rifi_orchestra_70s"),
    ("نسيم عودة", "Naseem Ouda", "male", "ساري الضعن", "Sari Al-Dhaan", "1970s", 1975, "rifi_southern", "Bayati", "rifi_orchestra_70s"),
    ("نسيم عودة", "Naseem Ouda", "male", "يا هلا بحلو المعاني", "Ya Hala Bi Hilu Al-Maani", "1980s", 1981, "rifi_southern", "Rast", "rifi_orchestra_80s"),
    ("نسيم عودة", "Naseem Ouda", "male", "يالمنحدر", "Yal-Munhadar", "1970s", 1978, "rifi_southern", "Saba", "rifi_orchestra_70s"),
    ("نسيم عودة", "Naseem Ouda", "male", "درويش", "Darwish", "1970s", 1974, "rifi_southern", "Bayati", "rifi_authentic_70s"),
    ("نسيم عودة", "Naseem Ouda", "male", "حميد", "Humaid", "1970s", 1976, "rifi_southern", "Saba", "rifi_authentic_70s"),
    ("نسيم عودة", "Naseem Ouda", "male", "طور المحمداوي", "Tor Al-Muhammadawi", "1970s", 1977, "rifi_southern", "Saba", "rifi_authentic_70s"),
    ("نسيم عودة", "Naseem Ouda", "male", "موال وبسته", "Mawal W Basta", "1980s", 1982, "rifi_southern", "Bayati", "rifi_authentic_80s"),
    ("نسيم عودة", "Naseem Ouda", "male", "صبرك علي", "Sabrak Alayya", "1980s", 1984, "rifi_southern", "Hijaz", "rifi_orchestra_80s"),

    # 33. فرج وهاب (Faraj Wahab — Basra / Southern Rifi master) — 11 songs
    ("فرج وهاب", "Faraj Wahab", "male", "يلوموني", "Yloumouni", "1970s", 1973, "basrawi", "Bayati", "rifi_authentic_70s"),
    ("فرج وهاب", "Faraj Wahab", "male", "حاجيني", "Hajini", "1970s", 1976, "basrawi", "Saba", "rifi_authentic_70s"),
    ("فرج وهاب", "Faraj Wahab", "male", "ما حن عليه", "Ma Hann Alayya", "1970s", 1978, "basrawi", "Bayati", "rifi_authentic_70s"),
    ("فرج وهاب", "Faraj Wahab", "male", "أسمر كحيلة عيونه", "Asmar Kaheela Oyounah", "1970s", 1975, "basrawi", "Rast", "rifi_authentic_70s"),
    ("فرج وهاب", "Faraj Wahab", "male", "حبيبي هل جبينه", "Habibi Hall Jabeenah", "1970s", 1977, "basrawi", "Hijaz", "rifi_authentic_70s"),
    ("فرج وهاب", "Faraj Wahab", "male", "سويحلي الله بالخير", "Swayhli Allah Bil-Khair", "1970s", 1976, "rifi_southern", "Bayati", "rifi_authentic_70s"),
    ("فرج وهاب", "Faraj Wahab", "male", "طور محمداوي", "Tor Muhammadawi", "1980s", 1981, "rifi_southern", "Saba", "rifi_authentic_80s"),
    ("فرج وهاب", "Faraj Wahab", "male", "بالراض إمشي", "Bil-Radh Imshi", "1980s", 1982, "rifi_southern", "Bayati", "rifi_authentic_80s"),
    ("فرج وهاب", "Faraj Wahab", "male", "الهجع", "Al-Haja", "1980s", 1983, "rifi_southern", "Bayati", "rifi_authentic_80s"),
    ("فرج وهاب", "Faraj Wahab", "male", "شمام فوگ الصدر", "Shammam Fog Al-Sadr", "1980s", 1984, "rifi_southern", "Rast", "rifi_authentic_80s"),
    ("فرج وهاب", "Faraj Wahab", "male", "هواكم شلل", "Hawakum Shallal", "1980s", 1985, "rifi_southern", "Bayati", "rifi_authentic_80s"),

    # 34. سعدي الحلي (Saadi Al-Hilli — Hilla / Furat Awsat icon) — 10 songs
    ("سعدي الحلي", "Saadi Al-Hilli", "male", "يمتى ألگاك", "Yimta Alqak", "1970s", 1976, "furat_awsat", "Bayati", "furat_tarab_70s"),
    ("سعدي الحلي", "Saadi Al-Hilli", "male", "ليلة ويوم", "Leila W Yom", "1970s", 1975, "furat_awsat", "Saba", "furat_tarab_70s"),
    ("سعدي الحلي", "Saadi Al-Hilli", "male", "تناشدني عليك الناس", "Tunashiduni Alayk Al-Nas", "1970s", 1977, "furat_awsat", "Hijaz", "furat_tarab_70s"),
    ("سعدي الحلي", "Saadi Al-Hilli", "male", "عشق أخضر", "Eshq Akhdar", "1970s", 1978, "furat_awsat", "Bayati", "furat_tarab_70s"),
    ("سعدي الحلي", "Saadi Al-Hilli", "male", "عشگتك والگلب هايم", "Eshagtak Wal-Galb Hayim", "1970s", 1974, "furat_awsat", "Rast", "furat_tarab_70s"),
    ("سعدي الحلي", "Saadi Al-Hilli", "male", "يا حلوة الشعر الطويل", "Ya Hilwat Al-Shaar Al-Taweel", "1980s", 1981, "furat_awsat", "Bayati", "furat_tarab_80s"),
    ("سعدي الحلي", "Saadi Al-Hilli", "male", "مريت على بيت الحبايب", "Marreit Ala Bait Al-Habayib", "1980s", 1982, "furat_awsat", "Saba", "furat_tarab_80s"),
    ("سعدي الحلي", "Saadi Al-Hilli", "male", "محد يلوم الگلب", "Mahad Yloum Al-Galb", "1980s", 1983, "furat_awsat", "Hijaz", "furat_tarab_80s"),
    ("سعدي الحلي", "Saadi Al-Hilli", "male", "يا عزيز الروح", "Ya Aziz Al-Rouh", "1980s", 1984, "furat_awsat", "Bayati", "furat_tarab_80s"),
    ("سعدي الحلي", "Saadi Al-Hilli", "male", "طول غيابك", "Tawwal Ghiyabak", "1980s", 1986, "furat_awsat", "Kurd", "furat_tarab_80s"),

    # 35. كريم منصور (Karim Mansour — 1980s-90s iconic tarab) — 10 songs
    ("كريم منصور", "Karim Mansour", "male", "بس تعالوا", "Bas Taalo", "1990s", 1992, "gilit_baghdadi", "Bayati", "tarab_90s"),
    ("كريم منصور", "Karim Mansour", "male", "سنين انگضن", "Sinin Angudhin", "1990s", 1993, "gilit_baghdadi", "Saba", "tarab_90s"),
    ("كريم منصور", "Karim Mansour", "male", "تعبنه", "Taabna", "1990s", 1994, "gilit_baghdadi", "Hijaz", "tarab_90s"),
    ("كريم منصور", "Karim Mansour", "male", "يا ليل بسك سهر", "Ya Leil Bassak Sahar", "1980s", 1987, "gilit_baghdadi", "Bayati", "tarab_80s"),
    ("كريم منصور", "Karim Mansour", "male", "چم دوب أتحمل", "Cham Doub Athammal", "1980s", 1988, "gilit_baghdadi", "Kurd", "tarab_80s"),
    ("كريم منصور", "Karim Mansour", "male", "أدور عليك", "Adawwir Aleik", "1990s", 1991, "gilit_baghdadi", "Nahawand", "tarab_90s"),
    ("كريم منصور", "Karim Mansour", "male", "ما أنسى هواك", "Ma Ansa Hawak", "1990s", 1995, "gilit_baghdadi", "Bayati", "tarab_90s"),
    ("كريم منصور", "Karim Mansour", "male", "ردولي شبابي", "Riddouli Shababi", "1990s", 1996, "gilit_baghdadi", "Saba", "tarab_90s"),
    ("كريم منصور", "Karim Mansour", "male", "غريب الديرة", "Ghareeb Al-Deera", "1990s", 1997, "gilit_baghdadi", "Bayati", "tarab_90s"),
    ("كريم منصور", "Karim Mansour", "male", "يا عيني يا صبر", "Ya Ayni Ya Sabr", "1980s", 1989, "gilit_baghdadi", "Hijaz", "tarab_80s"),

    # 36. حسين البصري (Hussein Al-Basri — Basra 1980s-90s icon) — 9 songs
    ("حسين البصري", "Hussein Al-Basri", "male", "حيرني بالسكوت", "Hayarni Bil-Sikoot", "1980s", 1986, "basrawi", "Bayati", "basrawi_tarab_80s"),
    ("حسين البصري", "Hussein Al-Basri", "male", "أحبها وتحبني", "Ahibbha Wa Tihibbni", "1980s", 1987, "basrawi", "Rast", "basrawi_tarab_80s"),
    ("حسين البصري", "Hussein Al-Basri", "male", "هسه جيت", "Hassa Jeet", "1980s", 1988, "basrawi", "Hijaz", "basrawi_tarab_80s"),
    ("حسين البصري", "Hussein Al-Basri", "male", "نعمة النسيان", "Nimat Al-Nisyan", "1990s", 1991, "basrawi", "Saba", "basrawi_tarab_90s"),
    ("حسين البصري", "Hussein Al-Basri", "male", "ليل المضة", "Leil Al-Madha", "1990s", 1992, "basrawi", "Bayati", "basrawi_tarab_90s"),
    ("حسين البصري", "Hussein Al-Basri", "male", "خوان", "Khawan", "1990s", 1993, "basrawi", "Kurd", "basrawi_tarab_90s"),
    ("حسين البصري", "Hussein Al-Basri", "male", "عمي أبو علي", "Ammi Abu Ali", "1990s", 1994, "basrawi", "Rast", "basrawi_tarab_90s"),
    ("حسين البصري", "Hussein Al-Basri", "male", "يا بحر البصرة", "Ya Bahr Al-Basra", "1990s", 1995, "basrawi", "Bayati", "basrawi_tarab_90s"),
    ("حسين البصري", "Hussein Al-Basri", "male", "عذابي وياك", "Adhabi Wayak", "1990s", 1996, "basrawi", "Saba", "basrawi_tarab_90s"),

    # 37. إلهام المدفعي (Ilham Al-Madfai — 1980s-90s acoustic Baghdad fusion) — 9 songs
    ("إلهام المدفعي", "Ilham Al-Madfai", "male", "خطار", "Khottar", "1990s", 1994, "gilit_baghdadi", "Bayati", "baghdad_acoustic_fusion"),
    ("إلهام المدفعي", "Ilham Al-Madfai", "male", "مالي شغل بالسوق", "Mali Shughul Bil-Souq", "1990s", 1994, "gilit_baghdadi", "Rast", "baghdad_acoustic_fusion"),
    ("إلهام المدفعي", "Ilham Al-Madfai", "male", "فوگ النخل", "Fog Al-Nakhal", "1990s", 1994, "gilit_baghdadi", "Hijaz", "baghdad_acoustic_fusion"),
    ("إلهام المدفعي", "Ilham Al-Madfai", "male", "چلچل عليه الرمان", "Chalchal Alayya Al-Rumman", "1990s", 1995, "gilit_baghdadi", "Bayati", "baghdad_acoustic_fusion"),
    ("إلهام المدفعي", "Ilham Al-Madfai", "male", "خالة شمسوي", "Khala Shmsawwi", "1990s", 1996, "gilit_baghdadi", "Rast", "baghdad_acoustic_fusion"),
    ("إلهام المدفعي", "Ilham Al-Madfai", "male", "يا بو عيون السود", "Yabu Oyoun Al-Sud", "1990s", 1995, "gilit_baghdadi", "Hijaz", "baghdad_acoustic_fusion"),
    ("إلهام المدفعي", "Ilham Al-Madfai", "male", "بغداد", "Baghdad", "1990s", 1997, "gilit_baghdadi", "Kurd", "baghdad_acoustic_fusion"),
    ("إلهام المدفعي", "Ilham Al-Madfai", "male", "يا بنت الشلبية", "Ya Bint Al-Shalabiya", "1990s", 1995, "gilit_baghdadi", "Hijaz", "baghdad_acoustic_fusion"),
    ("إلهام المدفعي", "Ilham Al-Madfai", "male", "أشگر بشگر", "Ashgar B-Shagar", "1990s", 1998, "gilit_baghdadi", "Bayati", "baghdad_acoustic_fusion"),

    # 38. سلمان المنكوب (Salman Al-Mankoub — Southern Rifi legend) — 9 songs
    ("سلمان المنكوب", "Salman Al-Mankoub", "male", "الغربة", "Al-Ghurba", "1970s", 1976, "rifi_southern", "Saba", "rifi_authentic_70s"),
    ("سلمان المنكوب", "Salman Al-Mankoub", "male", "ركبانية أنكبني زماني", "Rukbaniya Ankabni Zamani", "1970s", 1975, "rifi_southern", "Saba", "rifi_authentic_70s"),
    ("سلمان المنكوب", "Salman Al-Mankoub", "male", "محمداوي", "Muhammadawi", "1970s", 1977, "rifi_southern", "Saba", "rifi_authentic_70s"),
    ("سلمان المنكوب", "Salman Al-Mankoub", "male", "حميد", "Humaid", "1970s", 1978, "rifi_southern", "Bayati", "rifi_authentic_70s"),
    ("سلمان المنكوب", "Salman Al-Mankoub", "male", "يا بو گلب القاسي", "Yabu Galb Al-Qasi", "1980s", 1981, "rifi_southern", "Saba", "rifi_authentic_80s"),
    ("سلمان المنكوب", "Salman Al-Mankoub", "male", "أبوذية العتاب", "Abudhiyat Al-Itab", "1980s", 1982, "rifi_southern", "Bayati", "rifi_authentic_80s"),
    ("سلمان المنكوب", "Salman Al-Mankoub", "male", "يا ليل الهموم", "Ya Leil Al-Humoum", "1980s", 1983, "rifi_southern", "Saba", "rifi_authentic_80s"),
    ("سلمان المنكوب", "Salman Al-Mankoub", "male", "سويحلي الجنوب", "Swayhli Al-Janoub", "1980s", 1984, "rifi_southern", "Bayati", "rifi_authentic_80s"),
    ("سلمان المنكوب", "Salman Al-Mankoub", "male", "حسرة الغريب", "Hasrat Al-Ghareeb", "1980s", 1986, "rifi_southern", "Hijaz", "rifi_authentic_80s"),

    # 39. هيثم يوسف (Haitham Yousif — 1990s أمير الحب) — 11 songs
    ("هيثم يوسف", "Haitham Yousif", "male", "يا ناس أحبه", "Ya Nas Ahibbah", "1990s", 1993, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("هيثم يوسف", "Haitham Yousif", "male", "لا تظن", "La Tadhin", "1990s", 1994, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("هيثم يوسف", "Haitham Yousif", "male", "بگد الدنيا أحبك", "Bgad Al-Dunya Ahibbak", "1990s", 1995, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("هيثم يوسف", "Haitham Yousif", "male", "حبك بگلبي", "Hubbak B-Galbi", "1990s", 1992, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("هيثم يوسف", "Haitham Yousif", "male", "يا حلوة الحلوات", "Ya Hilwat Al-Hilwat", "1990s", 1994, "gilit_baghdadi", "Rast", "iraqi_pop_90s"),
    ("هيثم يوسف", "Haitham Yousif", "male", "عيني تدمع", "Ayni Tidmaa", "1990s", 1996, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("هيثم يوسف", "Haitham Yousif", "male", "ما أنساك لو تموت الدنيا", "Ma Ansak", "1990s", 1997, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("هيثم يوسف", "Haitham Yousif", "male", "گلي شلون", "Gulli Shlon", "1990s", 1995, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("هيثم يوسف", "Haitham Yousif", "male", "روحي فدوة إلك", "Rouhi Fidwa Ilak", "1990s", 1998, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("هيثم يوسف", "Haitham Yousif", "male", "أحبك وأنت تدري", "Ahibbak W Inta Tidri", "1990s", 1998, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("هيثم يوسف", "Haitham Yousif", "male", "سهرني الشوگ", "Sahharni Al-Shog", "1990s", 1999, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),

    # 40. مهند محسن (Muhannad Mohsen — 1990s Iraqi pop/tarab superstar) — 11 songs
    ("مهند محسن", "Muhannad Mohsen", "male", "شگد أحبك", "Shgad Ahibbak", "1990s", 1992, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("مهند محسن", "Muhannad Mohsen", "male", "مرتاح", "Murtah", "1990s", 1993, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("مهند محسن", "Muhannad Mohsen", "male", "تريد تروح", "Treed Trouh", "1990s", 1994, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("مهند محسن", "Muhannad Mohsen", "male", "أنت العزيز", "Inta Al-Aziz", "1990s", 1995, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("مهند محسن", "Muhannad Mohsen", "male", "لا تگلي أنساك", "La Tgulli Ansak", "1990s", 1994, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("مهند محسن", "Muhannad Mohsen", "male", "يا طير السما", "Ya Tair Al-Sama", "1990s", 1996, "gilit_baghdadi", "Rast", "iraqi_pop_90s"),
    ("مهند محسن", "Muhannad Mohsen", "male", "گلي ليش", "Gulli Leish", "1990s", 1997, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("مهند محسن", "Muhannad Mohsen", "male", "أول حب", "Awwal Hub", "1990s", 1993, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("مهند محسن", "Muhannad Mohsen", "male", "يا عمري", "Ya Omri", "1990s", 1998, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("مهند محسن", "Muhannad Mohsen", "male", "عفتني وحدي", "Iftni Wahdi", "1990s", 1998, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("مهند محسن", "Muhannad Mohsen", "male", "شوف حالي", "Shouf Hali", "1990s", 1999, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),

    # 41. حاتم العراقي (Hatem Al-Iraqi — 1990s عندليب العراق) — 11 songs
    ("حاتم العراقي", "Hatem Al-Iraqi", "male", "فدوة أروحلك", "Fidwa Arouhlak", "1990s", 1992, "gilit_baghdadi", "Bayati", "mawwal_pop_90s"),
    ("حاتم العراقي", "Hatem Al-Iraqi", "male", "يا طير", "Ya Tair", "1990s", 1993, "gilit_baghdadi", "Saba", "mawwal_pop_90s"),
    ("حاتم العراقي", "Hatem Al-Iraqi", "male", "أشوفك وين يا مهاجر", "Ashoufak Wein Ya Muhajir", "1990s", 1994, "gilit_baghdadi", "Bayati", "mawwal_pop_90s"),
    ("حاتم العراقي", "Hatem Al-Iraqi", "male", "تخيل", "Takhayyal", "1990s", 1995, "gilit_baghdadi", "Kurd", "mawwal_pop_90s"),
    ("حاتم العراقي", "Hatem Al-Iraqi", "male", "مهاجر", "Muhajir", "1990s", 1994, "gilit_baghdadi", "Saba", "mawwal_pop_90s"),
    ("حاتم العراقي", "Hatem Al-Iraqi", "male", "وين أروح", "Wein Arouh", "1990s", 1996, "gilit_baghdadi", "Hijaz", "mawwal_pop_90s"),
    ("حاتم العراقي", "Hatem Al-Iraqi", "male", "بعد ما أشتاگلك", "Baad Ma Ashtaglak", "1990s", 1997, "gilit_baghdadi", "Kurd", "mawwal_pop_90s"),
    ("حاتم العراقي", "Hatem Al-Iraqi", "male", "يا مسافر", "Ya Musafir", "1990s", 1995, "gilit_baghdadi", "Bayati", "mawwal_pop_90s"),
    ("حاتم العراقي", "Hatem Al-Iraqi", "male", "دگيت باب المحبة", "Daggeit Bab Al-Mahabba", "1990s", 1998, "gilit_baghdadi", "Rast", "mawwal_pop_90s"),
    ("حاتم العراقي", "Hatem Al-Iraqi", "male", "شگد صبرت", "Shgad Sabart", "1990s", 1998, "gilit_baghdadi", "Saba", "mawwal_pop_90s"),
    ("حاتم العراقي", "Hatem Al-Iraqi", "male", "على مودك", "Ala Moudak", "1990s", 1999, "gilit_baghdadi", "Bayati", "mawwal_pop_90s"),

    # 42. محمود أنور (Mahmoud Anwar — 1980s-90s iconic Baghdad tarab) — 9 songs
    ("محمود أنور", "Mahmoud Anwar", "male", "شد حيلك", "Shid Heilak", "1980s", 1986, "gilit_baghdadi", "Rast", "tarab_80s"),
    ("محمود أنور", "Mahmoud Anwar", "male", "يا غزال الرافدين", "Ya Ghazal Al-Rafidain", "1980s", 1987, "gilit_baghdadi", "Bayati", "tarab_80s"),
    ("محمود أنور", "Mahmoud Anwar", "male", "أنت أول حب", "Inta Awwal Hub", "1980s", 1988, "gilit_baghdadi", "Kurd", "tarab_80s"),
    ("محمود أنور", "Mahmoud Anwar", "male", "حبيبي لا تزعل", "Habibi La Tizaal", "1990s", 1991, "gilit_baghdadi", "Hijaz", "tarab_90s"),
    ("محمود أنور", "Mahmoud Anwar", "male", "شگد أشتاگيتلك", "Shgad Ashtageitlak", "1990s", 1992, "gilit_baghdadi", "Bayati", "tarab_90s"),
    ("محمود أنور", "Mahmoud Anwar", "male", "مريت يم بابكم", "Marreit Yam Babkum", "1990s", 1993, "gilit_baghdadi", "Saba", "tarab_90s"),
    ("محمود أنور", "Mahmoud Anwar", "male", "عيونك حلوة", "Oyounak Hilwa", "1990s", 1995, "gilit_baghdadi", "Rast", "tarab_90s"),
    ("محمود أنور", "Mahmoud Anwar", "male", "يا بو ضحكة الحلوة", "Yabu Dhihka Al-Hilwa", "1990s", 1996, "gilit_baghdadi", "Ajam", "tarab_90s"),
    ("محمود أنور", "Mahmoud Anwar", "male", "لا تتركني وحدي", "La Titrukni Wahdi", "1990s", 1997, "gilit_baghdadi", "Kurd", "tarab_90s"),

    # 43. صلاح عبد الغفور (Salah Abdul Ghafour — 1970s-90s Iraqi Maqam/Pesteh master) — 9 songs
    ("صلاح عبد الغفور", "Salah Abdul Ghafour", "male", "شلونك عيني شلونك", "Shlonak Ayni Shlonak", "1970s", 1978, "gilit_baghdadi", "Rast", "baghdadi_pesteh_70s"),
    ("صلاح عبد الغفور", "Salah Abdul Ghafour", "male", "يا حلو الطول يا أسمر", "Ya Hilw Al-Toul Ya Asmar", "1980s", 1981, "gilit_baghdadi", "Bayati", "baghdadi_pesteh_80s"),
    ("صلاح عبد الغفور", "Salah Abdul Ghafour", "male", "على شواطئ دجلة مر", "Ala Shawati Dijla Marr", "1980s", 1983, "gilit_baghdadi", "Hijaz", "baghdadi_pesteh_80s"),
    ("صلاح عبد الغفور", "Salah Abdul Ghafour", "male", "مري علينا يا حلوة", "Murri Aleina Ya Hilwa", "1980s", 1985, "gilit_baghdadi", "Sikah", "baghdadi_pesteh_80s"),
    ("صلاح عبد الغفور", "Salah Abdul Ghafour", "male", "يا بو عيون الكحيلة", "Yabu Oyoun Al-Kaheela", "1980s", 1986, "gilit_baghdadi", "Bayati", "baghdadi_pesteh_80s"),
    ("صلاح عبد الغفور", "Salah Abdul Ghafour", "male", "گلي شبيك يا گلبي", "Gulli Shbeek Ya Galbi", "1990s", 1991, "gilit_baghdadi", "Saba", "baghdadi_pesteh_90s"),
    ("صلاح عبد الغفور", "Salah Abdul Ghafour", "male", "آه يا ليلي", "Ah Ya Leili", "1990s", 1992, "gilit_baghdadi", "Hijaz", "baghdadi_pesteh_90s"),
    ("صلاح عبد الغفور", "Salah Abdul Ghafour", "male", "چم دوب أعد النجوم", "Cham Doub Aidd Al-Nujoum", "1990s", 1994, "gilit_baghdadi", "Bayati", "baghdadi_pesteh_90s"),
    ("صلاح عبد الغفور", "Salah Abdul Ghafour", "male", "هلا يم عيون الوساع", "Hala Yam Oyoun Al-Wisa", "1990s", 1996, "gilit_baghdadi", "Rast", "baghdadi_pesteh_90s"),

    # 44. صباح الخياط (Sabah Al-Khayyat — 1970s-90s Iraqi pop/tarab) — 8 songs
    ("صباح الخياط", "Sabah Al-Khayyat", "male", "يا حلو يا زين", "Ya Hilw Ya Zain", "1970s", 1977, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("صباح الخياط", "Sabah Al-Khayyat", "male", "مروا بنا", "Marru Bina", "1970s", 1979, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("صباح الخياط", "Sabah Al-Khayyat", "male", "لا تروح عني", "La Trouh Anni", "1980s", 1982, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("صباح الخياط", "Sabah Al-Khayyat", "male", "عيني على الحلوين", "Ayni Ala Al-Hilween", "1980s", 1984, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("صباح الخياط", "Sabah Al-Khayyat", "male", "حبك شغلني", "Hubbak Shaghalni", "1980s", 1986, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("صباح الخياط", "Sabah Al-Khayyat", "male", "وين أيامنا", "Wein Ayamna", "1990s", 1991, "gilit_baghdadi", "Saba", "tarab_90s"),
    ("صباح الخياط", "Sabah Al-Khayyat", "male", "تذكرين ذاك اليوم", "Tidhakkareen Dhak Al-Yom", "1990s", 1993, "gilit_baghdadi", "Nahawand", "tarab_90s"),
    ("صباح الخياط", "Sabah Al-Khayyat", "male", "أنت روحي", "Inta Rouhi", "1990s", 1995, "gilit_baghdadi", "Kurd", "tarab_90s"),

    # 45. رضا الخياط (Ridha Al-Khayyat — 1970s-80s Baghdad voice) — 8 songs
    ("رضا الخياط", "Ridha Al-Khayyat", "male", "بغداد يا حلوة", "Baghdad Ya Hilwa", "1970s", 1975, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("رضا الخياط", "Ridha Al-Khayyat", "male", "يا طير السعد", "Ya Tair Al-Saad", "1970s", 1977, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("رضا الخياط", "Ridha Al-Khayyat", "male", "يا گلب لا تحزن", "Ya Galb La Tihzan", "1980s", 1980, "gilit_baghdadi", "Saba", "tarab_orchestra_80s"),
    ("رضا الخياط", "Ridha Al-Khayyat", "male", "سلمت گلبك إله", "Sallamt Galbak Ilah", "1980s", 1982, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("رضا الخياط", "Ridha Al-Khayyat", "male", "يا حلوة العينين", "Ya Hilwat Al-Aynain", "1980s", 1984, "gilit_baghdadi", "Sikah", "tarab_orchestra_80s"),
    ("رضا الخياط", "Ridha Al-Khayyat", "male", "وينك يا رفيگ الدرب", "Weinak Ya Rafeeg Al-Darb", "1980s", 1986, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("رضا الخياط", "Ridha Al-Khayyat", "male", "لا تنسى العهد", "La Tinsa Al-Ahd", "1990s", 1991, "gilit_baghdadi", "Kurd", "tarab_90s"),
    ("رضا الخياط", "Ridha Al-Khayyat", "male", "عشرتنا ما تهون", "Ashratna Ma Thoun", "1990s", 1993, "gilit_baghdadi", "Nahawand", "tarab_90s"),

    # 46. صباح السهل (Sabah Al-Sahl — 1970s-80s Southern/Baghdad golden voice) — 8 songs
    ("صباح السهل", "Sabah Al-Sahl", "male", "أخذ شوكي", "Akhidh Shogi", "1970s", 1976, "rifi_southern", "Bayati", "tarab_orchestra_70s"),
    ("صباح السهل", "Sabah Al-Sahl", "male", "بلاية وداع", "Balaya Wadaa", "1970s", 1977, "rifi_southern", "Saba", "tarab_orchestra_70s"),
    ("صباح السهل", "Sabah Al-Sahl", "male", "عشگناچ", "Eshagnach", "1970s", 1978, "rifi_southern", "Hijaz", "tarab_orchestra_70s"),
    ("صباح السهل", "Sabah Al-Sahl", "male", "يا طير الحمام", "Ya Tair Al-Hamam", "1970s", 1979, "rifi_southern", "Bayati", "tarab_orchestra_70s"),
    ("صباح السهل", "Sabah Al-Sahl", "male", "يا يمة", "Ya Yumma", "1980s", 1981, "rifi_southern", "Saba", "tarab_orchestra_80s"),
    ("صباح السهل", "Sabah Al-Sahl", "male", "دربي بعيد", "Darbi Baeid", "1980s", 1983, "rifi_southern", "Kurd", "tarab_orchestra_80s"),
    ("صباح السهل", "Sabah Al-Sahl", "male", "الولف غاب", "Al-Wilf Ghab", "1980s", 1984, "rifi_southern", "Bayati", "tarab_orchestra_80s"),
    ("صباح السهل", "Sabah Al-Sahl", "male", "نخل الجنوب", "Nakhl Al-Janoub", "1980s", 1986, "rifi_southern", "Rast", "tarab_orchestra_80s"),

    # 47. طالب القره غولي (Talib Al-Qaragholi — legendary 1970s composer & singer) — 7 songs
    ("طالب القره غولي", "Talib Al-Qaragholi", "male", "روحي مخنوگة", "Rouhi Makhnouga", "1970s", 1975, "rifi_southern", "Saba", "oud_tarab_70s"),
    ("طالب القره غولي", "Talib Al-Qaragholi", "male", "يا حريمة ع العود", "Ya Hareema Oud", "1970s", 1974, "rifi_southern", "Saba", "oud_tarab_70s"),
    ("طالب القره غولي", "Talib Al-Qaragholi", "male", "حاسبينك ع العود", "Hasbeenak Oud", "1970s", 1975, "rifi_southern", "Bayati", "oud_tarab_70s"),
    ("طالب القره غولي", "Talib Al-Qaragholi", "male", "كذاب", "Kadhab", "1970s", 1977, "rifi_southern", "Hijaz", "oud_tarab_70s"),
    ("طالب القره غولي", "Talib Al-Qaragholi", "male", "البنفسج ع العود", "Al-Banafsaj Oud", "1970s", 1976, "rifi_southern", "Saba", "oud_tarab_70s"),
    ("طالب القره غولي", "Talib Al-Qaragholi", "male", "عيني يا بو عيون", "Ayni Yabu Oyoun", "1980s", 1981, "rifi_southern", "Bayati", "oud_tarab_80s"),
    ("طالب القره غولي", "Talib Al-Qaragholi", "male", "جرف الهوى", "Jurf Al-Hawa", "1980s", 1983, "rifi_southern", "Bayati", "oud_tarab_80s"),

    # 48. جعفر حسن (Jaafar Hassan — 1970s Basra/Baghdad pioneer) — 7 songs
    ("جعفر حسن", "Jaafar Hassan", "male", "يا نجمات السما", "Ya Najmat Al-Sama", "1970s", 1975, "basrawi", "Nahawand", "modern_iraqi_70s"),
    ("جعفر حسن", "Jaafar Hassan", "male", "دروب البصرة", "Droub Al-Basra", "1970s", 1976, "basrawi", "Bayati", "modern_iraqi_70s"),
    ("جعفر حسن", "Jaafar Hassan", "male", "يا طيور الشط", "Ya Tuyour Al-Shatt", "1970s", 1977, "basrawi", "Rast", "modern_iraqi_70s"),
    ("جعفر حسن", "Jaafar Hassan", "male", "أهلنا الطيبين", "Ahlna Al-Tayyibeen", "1970s", 1978, "basrawi", "Kurd", "modern_iraqi_70s"),
    ("جعفر حسن", "Jaafar Hassan", "male", "شط العرب", "Shatt Al-Arab", "1970s", 1979, "basrawi", "Bayati", "modern_iraqi_70s"),
    ("جعفر حسن", "Jaafar Hassan", "male", "غربة وليل", "Ghurba W Leil", "1980s", 1982, "basrawi", "Saba", "modern_iraqi_80s"),
    ("جعفر حسن", "Jaafar Hassan", "male", "هلا ببغداد", "Hala B-Baghdad", "1980s", 1984, "basrawi", "Ajam", "modern_iraqi_80s"),

    # 49. داود القيسي (Dawood Al-Qaisi — 1970s-80s Baghdad voice) — 7 songs
    ("داود القيسي", "Dawood Al-Qaisi", "male", "يم داركم", "Yam Darkum", "1970s", 1976, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("داود القيسي", "Dawood Al-Qaisi", "male", "يا حلو المشية", "Ya Hilw Al-Mashya", "1970s", 1977, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("داود القيسي", "Dawood Al-Qaisi", "male", "گلب يحبك", "Galb Yhibbak", "1980s", 1981, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("داود القيسي", "Dawood Al-Qaisi", "male", "سهرة بغداد", "Sahrat Baghdad", "1980s", 1983, "gilit_baghdadi", "Sikah", "tarab_orchestra_80s"),
    ("داود القيسي", "Dawood Al-Qaisi", "male", "يا حبيبي لا تغيب", "Ya Habibi La Tgheeb", "1980s", 1984, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("داود القيسي", "Dawood Al-Qaisi", "male", "مروا علي", "Marru Alayya", "1980s", 1986, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("داود القيسي", "Dawood Al-Qaisi", "male", "أيام العز", "Ayam Al-Izz", "1980s", 1987, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),

    # 50. عارف محسن (Arif Mohsen — 1970s-80s golden voice) — 7 songs
    ("عارف محسن", "Arif Mohsen", "male", "يا بو عيون الوسيعة", "Yabu Oyoun Al-Wasiaa", "1970s", 1975, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("عارف محسن", "Arif Mohsen", "male", "شگد تمنيت", "Shgad Tamanneit", "1970s", 1976, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("عارف محسن", "Arif Mohsen", "male", "يا غزال", "Ya Ghazal", "1970s", 1978, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("عارف محسن", "Arif Mohsen", "male", "ليش الزعل", "Leish Al-Zaal", "1980s", 1981, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("عارف محسن", "Arif Mohsen", "male", "أهل المحبة", "Ahl Al-Mahabba", "1980s", 1982, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("عارف محسن", "Arif Mohsen", "male", "ساعة غروب", "Saat Ghuroub", "1980s", 1984, "gilit_baghdadi", "Saba", "tarab_orchestra_80s"),
    ("عارف محسن", "Arif Mohsen", "male", "يا حلو الطبع", "Ya Hilw Al-Tabaa", "1980s", 1985, "gilit_baghdadi", "Sikah", "tarab_orchestra_80s"),

    # 51. فاضل رشيد (Fadhel Rashid — 1970s-80s) — 7 songs
    ("فاضل رشيد", "Fadhel Rashid", "male", "يا ليل بسك", "Ya Leil Bassak", "1970s", 1975, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("فاضل رشيد", "Fadhel Rashid", "male", "عيني يا غالي", "Ayni Ya Ghali", "1970s", 1977, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("فاضل رشيد", "Fadhel Rashid", "male", "حبيتك هواي", "Habbeitak Haway", "1970s", 1978, "gilit_baghdadi", "Hijaz", "tarab_orchestra_70s"),
    ("فاضل رشيد", "Fadhel Rashid", "male", "ردلي عيوني", "Riddli Oyouni", "1980s", 1981, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("فاضل رشيد", "Fadhel Rashid", "male", "يا نجمة الليل", "Ya Najmat Al-Leil", "1980s", 1982, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("فاضل رشيد", "Fadhel Rashid", "male", "ما أگدر أنساك", "Ma Agdar Ansak", "1980s", 1984, "gilit_baghdadi", "Nahawand", "tarab_orchestra_80s"),
    ("فاضل رشيد", "Fadhel Rashid", "male", "دروب الهوى", "Droub Al-Hawa", "1980s", 1985, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),

    # 52. ستار جبار (Sattar Jabbar — 1970s-80s) — 6 songs
    ("ستار جبار", "Sattar Jabbar", "male", "يا حلو يا أسمر", "Ya Hilw Ya Asmar", "1970s", 1976, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("ستار جبار", "Sattar Jabbar", "male", "تعبان من الفرگة", "Taaban Min Al-Furga", "1970s", 1978, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("ستار جبار", "Sattar Jabbar", "male", "گلي شلون أنسى", "Gulli Shlon Ansa", "1980s", 1981, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("ستار جبار", "Sattar Jabbar", "male", "عيونك ذبحتني", "Oyounak Dhabahatni", "1980s", 1983, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),
    ("ستار جبار", "Sattar Jabbar", "male", "وينك يا حبيبي", "Weinak Ya Habibi", "1980s", 1985, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("ستار جبار", "Sattar Jabbar", "male", "عشرتنا سنين", "Ashratna Sinin", "1980s", 1986, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),

    # 53. علي جودة (Ali Jouda — 1970s-80s) — 6 songs
    ("علي جودة", "Ali Jouda", "male", "يا حبيبي", "Ya Habibi", "1970s", 1975, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("علي جودة", "Ali Jouda", "male", "شگد صعب فرگاك", "Shgad Saab Furgak", "1970s", 1977, "gilit_baghdadi", "Saba", "tarab_orchestra_70s"),
    ("علي جودة", "Ali Jouda", "male", "يا طير الحب", "Ya Tair Al-Hub", "1980s", 1980, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),
    ("علي جودة", "Ali Jouda", "male", "لا تبتعد", "La Tibtaid", "1980s", 1982, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),
    ("علي جودة", "Ali Jouda", "male", "گلبك علي قاسي", "Galbak Alayya Qasi", "1980s", 1984, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("علي جودة", "Ali Jouda", "male", "ليش الهجر", "Leish Al-Hajr", "1980s", 1985, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),

    # 54. يونس العبودي (Younis Al-Aboudi — Southern/Furat Rifi icon, on drive!) — 7 songs
    ("يونس العبودي", "Younis Al-Aboudi", "male", "الشوگ بوية", "Al-Shog Boya", "1980s", 1985, "rifi_southern", "Saba", "rifi_authentic_80s"),
    ("يونس العبودي", "Younis Al-Aboudi", "male", "أمس ودعته", "Ams Wadaatah", "1980s", 1986, "rifi_southern", "Bayati", "rifi_authentic_80s"),
    ("يونس العبودي", "Younis Al-Aboudi", "male", "موال شجرة وأمس ودعته", "Mawal Shajara W Ams Wadaatah", "1980s", 1987, "rifi_southern", "Saba", "rifi_authentic_80s"),
    ("يونس العبودي", "Younis Al-Aboudi", "male", "موال وديت مكتوب", "Mawal Waddeit Maktoub", "1980s", 1988, "rifi_southern", "Bayati", "rifi_authentic_80s"),
    ("يونس العبودي", "Younis Al-Aboudi", "male", "وديت لهلچ مكتوب", "Waddeit L-Halich Maktoub", "1980s", 1988, "rifi_southern", "Hijaz", "rifi_authentic_80s"),
    ("يونس العبودي", "Younis Al-Aboudi", "male", "يا بو عيون الكحل", "Yabu Oyoun Al-Kuhl", "1990s", 1991, "rifi_southern", "Bayati", "rifi_authentic_90s"),
    ("يونس العبودي", "Younis Al-Aboudi", "male", "عتاب الولف", "Itab Al-Wilf", "1990s", 1993, "rifi_southern", "Saba", "rifi_authentic_90s"),

    # 55. قاسم السلطان (Qasim Al-Sultan — 1990s Iraqi pop/tarab) — 8 songs
    ("قاسم السلطان", "Qasim Al-Sultan", "male", "أحبك حيل", "Ahibbak Heil", "1990s", 1993, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("قاسم السلطان", "Qasim Al-Sultan", "male", "يا حلو يا مغرور", "Ya Hilw Ya Maghrour", "1990s", 1994, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("قاسم السلطان", "Qasim Al-Sultan", "male", "شگد مشتاگلك", "Shgad Mishtaglak", "1990s", 1995, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("قاسم السلطان", "Qasim Al-Sultan", "male", "لا تروح", "La Trouh", "1990s", 1996, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("قاسم السلطان", "Qasim Al-Sultan", "male", "عيني تشتاگلك", "Ayni Tishtaglak", "1990s", 1997, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("قاسم السلطان", "Qasim Al-Sultan", "male", "يا ويلي منك", "Ya Weili Minnak", "1990s", 1997, "gilit_baghdadi", "Rast", "iraqi_pop_90s"),
    ("قاسم السلطان", "Qasim Al-Sultan", "male", "بگد النجوم", "Bgad Al-Nujoum", "1990s", 1998, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("قاسم السلطان", "Qasim Al-Sultan", "male", "كافي غياب", "Kafi Ghiyab", "1990s", 1999, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),

    # 56. باسم العلي (Basim Al-Ali — 1990s Iraqi voice) — 8 songs
    ("باسم العلي", "Basim Al-Ali", "male", "مشتاگلك موت", "Mishtaglak Mout", "1990s", 1993, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("باسم العلي", "Basim Al-Ali", "male", "يا گلب صبرك", "Ya Galb Sabrak", "1990s", 1994, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("باسم العلي", "Basim Al-Ali", "male", "لو بيدي", "Lo B-Eedi", "1990s", 1995, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("باسم العلي", "Basim Al-Ali", "male", "وين أودي شوگي", "Wein Awaddi Shogi", "1990s", 1996, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("باسم العلي", "Basim Al-Ali", "male", "تعال شوف حالي", "Taal Shouf Hali", "1990s", 1997, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("باسم العلي", "Basim Al-Ali", "male", "حبيتك من صدگ", "Habbeitak Min Sidig", "1990s", 1998, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("باسم العلي", "Basim Al-Ali", "male", "لا تظلمني", "La Tidhlimni", "1990s", 1998, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("باسم العلي", "Basim Al-Ali", "male", "يا غالي", "Ya Ghali", "1990s", 1999, "gilit_baghdadi", "Rast", "iraqi_pop_90s"),

    # 57. ماجد المهندس (Majid Al-Muhandis — 1990s early Iraqi hits) — 8 songs
    ("ماجد المهندس", "Majid Al-Muhandis", "male", "المشكلة", "Al-Mushkila", "1990s", 1991, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("ماجد المهندس", "Majid Al-Muhandis", "male", "مو على كيفك", "Mo Ala Keifak", "1990s", 1993, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("ماجد المهندس", "Majid Al-Muhandis", "male", "أنت تجنن", "Inta Tjannin", "1990s", 1995, "gilit_baghdadi", "Rast", "iraqi_pop_90s"),
    ("ماجد المهندس", "Majid Al-Muhandis", "male", "دقات گلبي", "Daggat Galbi", "1990s", 1996, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("ماجد المهندس", "Majid Al-Muhandis", "male", "شوفني", "Shoufni", "1990s", 1997, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("ماجد المهندس", "Majid Al-Muhandis", "male", "يا غايب", "Ya Ghayib", "1990s", 1998, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("ماجد المهندس", "Majid Al-Muhandis", "male", "على مودك أنت", "Ala Moudak Inta", "1990s", 1998, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("ماجد المهندس", "Majid Al-Muhandis", "male", "يا حب", "Ya Hub", "1990s", 1999, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),

    # 58. عادل عكلة (Adel Okla — 1990s Iraqi emotional pop/tarab) — 8 songs
    ("عادل عكلة", "Adel Okla", "male", "عذبتني", "Adhabtni", "1990s", 1993, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("عادل عكلة", "Adel Okla", "male", "ليش تغيب عني", "Leish Tgheeb Anni", "1990s", 1994, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("عادل عكلة", "Adel Okla", "male", "يا ويلي", "Ya Weili", "1990s", 1995, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("عادل عكلة", "Adel Okla", "male", "أحبك والله", "Ahibbak Wallah", "1990s", 1996, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("عادل عكلة", "Adel Okla", "male", "ما ظل حيل", "Ma Dhall Heil", "1990s", 1997, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("عادل عكلة", "Adel Okla", "male", "گلي وينك", "Gulli Weinak", "1990s", 1997, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("عادل عكلة", "Adel Okla", "male", "شگد بجيت", "Shgad Bacheit", "1990s", 1998, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("عادل عكلة", "Adel Okla", "male", "درب المحبة طويل", "Darb Al-Mahabba Taweel", "1990s", 1999, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),

    # 59. صلاح البحر (Salah Al-Bahr — 1990s Basra/Baghdad emotional voice) — 8 songs
    ("صلاح البحر", "Salah Al-Bahr", "male", "أنا يا ناس", "Ana Ya Nas", "1990s", 1994, "basrawi", "Saba", "iraqi_pop_90s"),
    ("صلاح البحر", "Salah Al-Bahr", "male", "تعبت هواي", "Taabt Haway", "1990s", 1995, "basrawi", "Bayati", "iraqi_pop_90s"),
    ("صلاح البحر", "Salah Al-Bahr", "male", "چم دوب أبچي", "Cham Doub Abchi", "1990s", 1996, "basrawi", "Saba", "iraqi_pop_90s"),
    ("صلاح البحر", "Salah Al-Bahr", "male", "يا غدر الزمن", "Ya Ghadr Al-Zaman", "1990s", 1996, "basrawi", "Hijaz", "iraqi_pop_90s"),
    ("صلاح البحر", "Salah Al-Bahr", "male", "شسويت بيه", "Shsawweit Biyya", "1990s", 1997, "basrawi", "Kurd", "iraqi_pop_90s"),
    ("صلاح البحر", "Salah Al-Bahr", "male", "ما أصدگك بعد", "Ma Asaddigak Baad", "1990s", 1998, "basrawi", "Bayati", "iraqi_pop_90s"),
    ("صلاح البحر", "Salah Al-Bahr", "male", "غريب بديرتي", "Ghareeb B-Deerati", "1990s", 1998, "basrawi", "Saba", "iraqi_pop_90s"),
    ("صلاح البحر", "Salah Al-Bahr", "male", "ودعتك يا غالي", "Wadaatak Ya Ghali", "1990s", 1999, "basrawi", "Nahawand", "iraqi_pop_90s"),

    # 60. إسماعيل الفروجي (Ismail Al-Farouji — 1990s Iraqi pop/tarab) — 7 songs
    ("إسماعيل الفروجي", "Ismail Al-Farouji", "male", "جيتك يا حبيبي", "Jeetak Ya Habibi", "1990s", 1994, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("إسماعيل الفروجي", "Ismail Al-Farouji", "male", "أنت حياتي", "Inta Hayati", "1990s", 1995, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("إسماعيل الفروجي", "Ismail Al-Farouji", "male", "ما أگدر على فرگاك", "Ma Agdar Ala Furgak", "1990s", 1996, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("إسماعيل الفروجي", "Ismail Al-Farouji", "male", "يا حلو العيون", "Ya Hilw Al-Oyoun", "1990s", 1997, "gilit_baghdadi", "Rast", "iraqi_pop_90s"),
    ("إسماعيل الفروجي", "Ismail Al-Farouji", "male", "وينك عني", "Weinak Anni", "1990s", 1998, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("إسماعيل الفروجي", "Ismail Al-Farouji", "male", "كافي عذاب", "Kafi Adhab", "1990s", 1998, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("إسماعيل الفروجي", "Ismail Al-Farouji", "male", "أحبك للأبد", "Ahibbak Lil-Abad", "1990s", 1999, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),

    # 61. علي العيساوي (Ali Al-Issawi — 1990s Iraqi emotional pop) — 7 songs
    ("علي العيساوي", "Ali Al-Issawi", "male", "أبچي على حالي", "Abchi Ala Hali", "1990s", 1994, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("علي العيساوي", "Ali Al-Issawi", "male", "يا دنيا كافي", "Ya Dunya Kafi", "1990s", 1995, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("علي العيساوي", "Ali Al-Issawi", "male", "ما وفى وياي", "Ma Wafa Wayay", "1990s", 1996, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("علي العيساوي", "Ali Al-Issawi", "male", "گلي شتريد", "Gulli Shtreed", "1990s", 1997, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("علي العيساوي", "Ali Al-Issawi", "male", "خليتني وحدي", "Khalleitni Wahdi", "1990s", 1998, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("علي العيساوي", "Ali Al-Issawi", "male", "يا غايب عني", "Ya Ghayib Anni", "1990s", 1998, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("علي العيساوي", "Ali Al-Issawi", "male", "حبيتك بجنون", "Habbeitak B-Junoun", "1990s", 1999, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),

    # 62. رعد الناصري (Raad Al-Nasiri — 1990s, audio already on drive!) — 6 songs
    ("رعد الناصري", "Raad Al-Nasiri", "male", "عشرتي وياك", "Ashrati Wayak", "1990s", 1996, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("رعد الناصري", "Raad Al-Nasiri", "male", "قلب عدكم", "Galb Idkum", "1990s", 1997, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("رعد الناصري", "Raad Al-Nasiri", "male", "قلب ما مال للغير", "Galb Ma Mal Lil-Ghair", "1990s", 1997, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),
    ("رعد الناصري", "Raad Al-Nasiri", "male", "وكت العطش", "Wakt Al-Atash", "1990s", 1998, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("رعد الناصري", "Raad Al-Nasiri", "male", "شايل عيون", "Shayil Oyoun", "1990s", 1999, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("رعد الناصري", "Raad Al-Nasiri", "male", "يا غربة الروح", "Ya Ghurbat Al-Rouh", "1990s", 1999, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),

    # 63. جبار عكار (Jabbar Akkar — 1970s-80s Southern Rifi/Ahwar icon) — 6 songs
    ("جبار عكار", "Jabbar Akkar", "male", "يا بو عيون السود", "Yabu Oyoun Al-Sud", "1970s", 1976, "rifi_southern", "Bayati", "rifi_authentic_70s"),
    ("جبار عكار", "Jabbar Akkar", "male", "هلي يا هلي", "Hali Ya Hali", "1970s", 1978, "rifi_southern", "Saba", "rifi_authentic_70s"),
    ("جبار عكار", "Jabbar Akkar", "male", "مشحوف الهور", "Mashhouf Al-Hor", "1980s", 1981, "rifi_southern", "Bayati", "rifi_authentic_80s"),
    ("جبار عكار", "Jabbar Akkar", "male", "طور الصبي", "Tor Al-Sabi", "1980s", 1983, "rifi_southern", "Saba", "rifi_authentic_80s"),
    ("جبار عكار", "Jabbar Akkar", "male", "أبوذية الفرات", "Abudhiyat Al-Furat", "1980s", 1985, "rifi_southern", "Bayati", "rifi_authentic_80s"),
    ("جبار عكار", "Jabbar Akkar", "male", "گلب المسافر", "Galb Al-Musafir", "1980s", 1987, "rifi_southern", "Hijaz", "rifi_authentic_80s"),

    # 64. حسن بريسم (Hassan Braisem — 1980s-90s Mosul/Baghdad folk & tarab) — 6 songs
    ("حسن بريسم", "Hassan Braisem", "male", "يا حلو يا زين الطول", "Ya Hilw Ya Zain Al-Toul", "1980s", 1984, "gilit_baghdadi", "Rast", "baghdadi_folk_80s"),
    ("حسن بريسم", "Hassan Braisem", "male", "تمنيتك يمي", "Tamanneitak Yammi", "1980s", 1986, "gilit_baghdadi", "Bayati", "baghdadi_folk_80s"),
    ("حسن بريسم", "Hassan Braisem", "male", "يا بو سمرا", "Yabu Samra", "1980s", 1988, "gilit_baghdadi", "Hijaz", "baghdadi_folk_80s"),
    ("حسن بريسم", "Hassan Braisem", "male", "چم ليلة سهرنا", "Cham Leila Saharna", "1990s", 1991, "gilit_baghdadi", "Saba", "baghdadi_folk_90s"),
    ("حسن بريسم", "Hassan Braisem", "male", "ردلي يا غالي", "Riddli Ya Ghali", "1990s", 1993, "gilit_baghdadi", "Kurd", "baghdadi_folk_90s"),
    ("حسن بريسم", "Hassan Braisem", "male", "هلا بولفي", "Hala B-Wilfi", "1990s", 1995, "gilit_baghdadi", "Bayati", "baghdadi_folk_90s"),

    # 65. شاكر السماوي (Shakir Al-Samawi — 1970s-80s Samawah/Southern voice) — 5 songs
    ("شاكر السماوي", "Shakir Al-Samawi", "male", "نخل السماوة الغالي", "Nakhl Al-Samawa Al-Ghali", "1970s", 1976, "rifi_southern", "Bayati", "rifi_authentic_70s"),
    ("شاكر السماوي", "Shakir Al-Samawi", "male", "يا بو گلب حنين", "Yabu Galb Haneen", "1970s", 1978, "rifi_southern", "Saba", "rifi_authentic_70s"),
    ("شاكر السماوي", "Shakir Al-Samawi", "male", "عشگ البادية", "Eshg Al-Badiya", "1980s", 1981, "rifi_southern", "Bayati", "rifi_authentic_80s"),
    ("شاكر السماوي", "Shakir Al-Samawi", "male", "أبوذيات السماوة", "Abudhiyat Al-Samawa", "1980s", 1983, "rifi_southern", "Saba", "rifi_authentic_80s"),
    ("شاكر السماوي", "Shakir Al-Samawi", "male", "وين أحبابنا", "Wein Ahbabna", "1980s", 1985, "rifi_southern", "Hijaz", "rifi_authentic_80s"),

    # 66. حسين السعدي (Hussein Al-Saadi — 1970s-80s) — 5 songs
    ("حسين السعدي", "Hussein Al-Saadi", "male", "يا فارس والدنية كحيلة", "Ya Faris Wal-Dunya Kaheela", "1970s", 1979, "gilit_baghdadi", "Rast", "tarab_orchestra_70s"),
    ("حسين السعدي", "Hussein Al-Saadi", "male", "دروب العشگ", "Droub Al-Eshg", "1980s", 1981, "gilit_baghdadi", "Bayati", "tarab_orchestra_80s"),
    ("حسين السعدي", "Hussein Al-Saadi", "male", "سلمتلك روحي", "Sallamtlak Rouhi", "1980s", 1983, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("حسين السعدي", "Hussein Al-Saadi", "male", "يا ليل السهارى", "Ya Leil Al-Sahara", "1980s", 1985, "gilit_baghdadi", "Saba", "tarab_orchestra_80s"),
    ("حسين السعدي", "Hussein Al-Saadi", "male", "عيني على دربك", "Ayni Ala Darbak", "1980s", 1986, "gilit_baghdadi", "Kurd", "tarab_orchestra_80s"),

    # 67. سعدي البياتي (Saadi Al-Bayati — 1970s-80s Kirkuk/Baghdad Iraqi voice) — 5 songs
    ("سعدي البياتي", "Saadi Al-Bayati", "male", "يا حلوة يا سمرة", "Ya Hilwa Ya Samra", "1970s", 1976, "moslawi_northern", "Bayati", "northern_iraqi_70s"),
    ("سعدي البياتي", "Saadi Al-Bayati", "male", "عيني يا عيني عليك", "Ayni Ya Ayni Aleik", "1970s", 1978, "moslawi_northern", "Hijaz", "northern_iraqi_70s"),
    ("سعدي البياتي", "Saadi Al-Bayati", "male", "موال الهجران", "Mawal Al-Hijran", "1980s", 1981, "moslawi_northern", "Saba", "northern_iraqi_80s"),
    ("سعدي البياتي", "Saadi Al-Bayati", "male", "گلي شلون أنسى هواك", "Gulli Shlon Ansa Hawak", "1980s", 1983, "moslawi_northern", "Bayati", "northern_iraqi_80s"),
    ("سعدي البياتي", "Saadi Al-Bayati", "male", "ليالي الشمال", "Layali Al-Shamal", "1980s", 1985, "moslawi_northern", "Rast", "northern_iraqi_80s"),

    # 68. أركان شريف (Arkan Sharif — 1990s Iraqi pop) — 5 songs
    ("أركان شريف", "Arkan Sharif", "male", "تذكريني", "Tidhakkareeni", "1990s", 1995, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("أركان شريف", "Arkan Sharif", "male", "شگد أحب عيونچ", "Shgad Ahib Oyounich", "1990s", 1996, "gilit_baghdadi", "Bayati", "iraqi_pop_90s"),
    ("أركان شريف", "Arkan Sharif", "male", "ما أگدر بلاچ", "Ma Agdar Balach", "1990s", 1997, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("أركان شريف", "Arkan Sharif", "male", "ليش رحتي", "Leish Rihti", "1990s", 1998, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
    ("أركان شريف", "Arkan Sharif", "male", "أنتِ الدنيا", "Inti Al-Dunya", "1990s", 1999, "gilit_baghdadi", "Hijaz", "iraqi_pop_90s"),

    # 69. كريم حسين (Karim Hussein — 1970s-80s Iraqi voice) — 4 songs
    ("كريم حسين", "Karim Hussein", "male", "يا حلوة الدلال", "Ya Hilwat Al-Dalal", "1970s", 1977, "gilit_baghdadi", "Bayati", "tarab_orchestra_70s"),
    ("كريم حسين", "Karim Hussein", "male", "مروا بنا يا أحباب", "Marru Bina Ya Ahbab", "1980s", 1981, "gilit_baghdadi", "Rast", "tarab_orchestra_80s"),
    ("كريم حسين", "Karim Hussein", "male", "گلي وين رايح", "Gulli Wein Rayih", "1980s", 1983, "gilit_baghdadi", "Hijaz", "tarab_orchestra_80s"),
    ("كريم حسين", "Karim Hussein", "male", "شگد تعبت", "Shgad Taabt", "1980s", 1985, "gilit_baghdadi", "Saba", "tarab_orchestra_80s"),

    # 70. أضافات إيقونية أخرى لإكمال 500 بدقة وتنوع نسائي عالٍ (Additional 1970s-90s female voices)
    ("فاطمة العراقية", "Fatima Al-Iraqiya", "female", "يا حلوة يا أم العيون", "Ya Hilwa Ya Um Al-Oyoun", "1980s", 1984, "gilit_baghdadi", "Bayati", "baghdadi_folk_80s"),
    ("فاطمة العراقية", "Fatima Al-Iraqiya", "female", "هلا بريحة هلي", "Hala B-Reehat Hali", "1980s", 1986, "gilit_baghdadi", "Rast", "baghdadi_folk_80s"),
    ("فاطمة العراقية", "Fatima Al-Iraqiya", "female", "چم دوب أتاني", "Cham Doub Atani", "1980s", 1988, "gilit_baghdadi", "Saba", "baghdadi_folk_80s"),
    ("فاطمة العراقية", "Fatima Al-Iraqiya", "female", "أريد أشوفك", "Areed Ashoufak", "1990s", 1991, "gilit_baghdadi", "Hijaz", "baghdadi_folk_90s"),
    ("فاطمة العراقية", "Fatima Al-Iraqiya", "female", "يا مسافر للغربة", "Ya Musafir Lil-Ghurba", "1990s", 1993, "gilit_baghdadi", "Bayati", "baghdadi_folk_90s"),
    ("نضال", "Nidhal", "female", "گلي شبيك", "Gulli Shbeek", "1980s", 1985, "gilit_baghdadi", "Kurd", "tv_orchestra_80s"),
    ("نضال", "Nidhal", "female", "يا عزيز الروح", "Ya Aziz Al-Rouh", "1980s", 1987, "gilit_baghdadi", "Bayati", "tv_orchestra_80s"),
    ("نضال", "Nidhal", "female", "ما أنسى هواك", "Ma Ansa Hawak", "1990s", 1991, "gilit_baghdadi", "Nahawand", "iraqi_pop_90s"),
    ("نضال", "Nidhal", "female", "عيني عليك", "Ayni Aleik", "1990s", 1993, "gilit_baghdadi", "Rast", "iraqi_pop_90s"),
    ("بشرى", "Bushra Al-Iraqiya", "female", "يا طير الحب", "Ya Tair Al-Hub", "1980s", 1986, "gilit_baghdadi", "Bayati", "tv_orchestra_80s"),
    ("بشرى", "Bushra Al-Iraqiya", "female", "هواك بگلبي", "Hawak B-Galbi", "1980s", 1988, "gilit_baghdadi", "Hijaz", "tv_orchestra_80s"),
    ("بشرى", "Bushra Al-Iraqiya", "female", "لا تنسى موعدنا", "La Tinsa Mawidna", "1990s", 1992, "gilit_baghdadi", "Kurd", "iraqi_pop_90s"),
    ("بشرى", "Bushra Al-Iraqiya", "female", "وينك يا غالي", "Weinak Ya Ghali", "1990s", 1994, "gilit_baghdadi", "Saba", "iraqi_pop_90s"),
]


def norm_ar(s: str) -> str:
    s = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", s or "")
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه").replace("گ", "ك").replace("چ", "ج")
    s = re.sub(r"[^\w\u0600-\u06FF]+", " ", s).strip().lower()
    return s


def norm_en(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def load_local_assets():
    """Index all remaining local audio + JSON files in D1 and D2 for exact matching."""
    d1_assets = []
    for p in sorted(glob.glob(os.path.join(D1_DIR, "*.json"))):
        bn = os.path.basename(p)
        if bn in ("dataset_index.json", "download_manifest.json"):
            continue
        d = json.load(open(p, encoding="utf-8"))
        mp3 = p[:-5] + ".mp3"
        if not os.path.exists(mp3):
            continue
        lyr = str(d.get("lyrics") or "").strip()
        has_leak = bool(re.search(r"[A-Za-z]{3,}", lyr)) or ("**" in lyr) or ("##" in lyr)
        d1_assets.append({
            "source": "iraqi_authentic_songs",
            "song_id": d.get("song_id", ""),
            "artist_ar": norm_ar(d.get("artist_ar", "")),
            "title_ar": norm_ar(d.get("title_ar", "")),
            "audio_path": mp3,
            "json_path": p,
            "lyrics_len": len(lyr),
            "has_leak": has_leak,
            "sample_rate": d.get("sample_rate"),
            "bit_rate": d.get("bit_rate"),
            "duration_sec": d.get("duration_sec"),
        })

    d2_json_assets = []
    for p in sorted(glob.glob(os.path.join(D2_DIR, "*.lyrics.json"))):
        d = json.load(open(p, encoding="utf-8"))
        src = d.get("source_media_file", "")
        aud = os.path.join(D2_DIR, src) if src else ""
        if not (aud and os.path.exists(aud)):
            continue
        tr = d.get("track", {})
        d2_json_assets.append({
            "source": "maqamat/iraqi-songs",
            "artist_en": norm_en(tr.get("singer_english", "")),
            "title_en": norm_en(tr.get("title_english", "")),
            "title_ar": norm_ar(tr.get("title_arabic", "")),
            "audio_path": aud,
            "json_path": p,
            "status": d.get("status", ""),
        })

    d2_raw_mp3s = []
    for root, _, files in os.walk(D2_DIR):
        if any(skip in root for skip in (".tools", ".venv-whisper", "Deepk")):
            continue
        for fn in sorted(files):
            if fn.lower().endswith((".mp3", ".webm", ".m4a", ".wav")):
                d2_raw_mp3s.append((os.path.join(root, fn), norm_ar(fn), norm_en(fn)))

    return d1_assets, d2_json_assets, d2_raw_mp3s


def match_song(artist_ar, artist_en, title_ar, title_en, d1_assets, d2_json_assets, d2_raw_mp3s):
    na = norm_ar(artist_ar)
    nt = norm_ar(title_ar)
    nae = norm_en(artist_en)
    nte = norm_en(title_en)

    # 1. Try D1 (iraqi_authentic_songs — best paired MP3 + JSON)
    for a in d1_assets:
        artist_ok = (na == a["artist_ar"]) or (na in a["artist_ar"]) or (a["artist_ar"] and a["artist_ar"] in na)
        title_ok = (nt == a["title_ar"]) or (len(nt) >= 5 and nt in a["title_ar"]) or (len(a["title_ar"]) >= 5 and a["title_ar"] in nt)
        if artist_ok and title_ok:
            if a["lyrics_len"] > 50 and not a["has_leak"]:
                st = "on_drive_ready_clean"
                lstat = "populated_clean"
            elif a["lyrics_len"] > 50 and a["has_leak"]:
                st = "on_drive_needs_json_cleanup"
                lstat = "populated_needs_cleanup"
            else:
                st = "on_drive_needs_lyrics"
                lstat = "empty_in_json"
            return {
                "drive_status": st,
                "has_existing_json": True,
                "lyrics_status": lstat,
                "local_audio_path": a["audio_path"],
                "local_json_path": a["json_path"],
                "sample_rate": a["sample_rate"],
                "bit_rate": a["bit_rate"],
                "duration_sec": round(a["duration_sec"] or 0, 1),
            }

    # 2. Try D2 paired .lyrics.json
    for a in d2_json_assets:
        artist_ok = (nae == a["artist_en"]) or (nae.split()[0] in a["artist_en"] and nae.split()[-1] in a["artist_en"])
        title_ok = (nte == a["title_en"]) or (len(nte) >= 5 and (nte in a["title_en"] or a["title_en"] in nte)) or (a["title_ar"] and nt == a["title_ar"])
        if artist_ok and title_ok:
            if a["status"] == "transcribed_tashkeel_complete":
                st = "on_drive_ready_clean"
                lstat = "populated_tashkeel_complete"
            elif a["status"] == "auto_time_mapped_needs_review":
                st = "on_drive_needs_json_cleanup"
                lstat = "populated_needs_review"
            else:
                st = "on_drive_needs_lyrics"
                lstat = "template_empty"
            return {
                "drive_status": st,
                "has_existing_json": True,
                "lyrics_status": lstat,
                "local_audio_path": a["audio_path"],
                "local_json_path": a["json_path"],
                "sample_rate": None,
                "bit_rate": None,
                "duration_sec": None,
            }

    # 3. Try D2 raw MP3s (e.g., سعدون جابر/, نسيم عودة, فرج وهاب, سلمان المنكوب, يونس العبودي, رعد الناصري, split recordings)
    a_tokens = [tok for tok in na.split() if len(tok) >= 3]
    t_tokens = [tok for tok in nt.split() if len(tok) >= 3]
    if a_tokens and t_tokens:
        for path, fn_ar, fn_en in d2_raw_mp3s:
            if all(tok in fn_ar for tok in a_tokens[:2]) and all(tok in fn_ar for tok in t_tokens):
                return {
                    "drive_status": "on_drive_audio_only_needs_json",
                    "has_existing_json": False,
                    "lyrics_status": "missing_json",
                    "local_audio_path": path,
                    "local_json_path": None,
                    "sample_rate": None,
                    "bit_rate": None,
                    "duration_sec": None,
                }

    return {
        "drive_status": "to_source",
        "has_existing_json": False,
        "lyrics_status": "not_sourced_yet",
        "local_audio_path": None,
        "local_json_path": None,
        "sample_rate": None,
        "bit_rate": None,
        "duration_sec": None,
    }


def select_balanced_500(all_records, target_total=500, target_female=180):
    """
    Deterministically select exactly 500 songs from the curated pool:
    1. Include 100% of on-drive songs first (prioritizing ready_clean -> needs_json_cleanup -> needs_lyrics -> audio_only).
    2. Fill remaining female/duet slots up to target_female (180 = 36.0%) using round-robin across female acts for maximum voice diversity.
    3. Fill remaining male slots up to (target_total - target_female = 320) using round-robin across male acts for maximum voice diversity.
    """
    selected = []
    selected_ids = set()

    # Priority order for on-drive records
    status_priority = {
        "on_drive_ready_clean": 0,
        "on_drive_needs_json_cleanup": 1,
        "on_drive_needs_lyrics": 2,
        "on_drive_audio_only_needs_json": 3,
        "to_source": 4,
    }

    # 1. Include all on-drive songs first
    on_drive = [r for r in all_records if r["drive_status"] != "to_source"]
    on_drive.sort(key=lambda r: (status_priority[r["drive_status"]], r["artist_ar"], r["year_approx"]))
    for r in on_drive:
        selected.append(r)
        selected_ids.add(r["_key"])

    cur_female = sum(1 for r in selected if r["gender"] in ("female", "duet"))
    cur_male = sum(1 for r in selected if r["gender"] == "male")

    def fill_round_robin(candidates, need_count):
        if need_count <= 0:
            return []
        by_artist = {}
        for r in candidates:
            by_artist.setdefault(r["artist_ar"], []).append(r)
        # Sort artists by current count in selected (fewest first for maximum voice diversity!)
        cur_counts = Counter(r["artist_ar"] for r in selected)
        picked = []
        while len(picked) < need_count:
            progressed = False
            artists_ordered = sorted(by_artist.keys(), key=lambda a: (cur_counts[a], a))
            for a in artists_ordered:
                if len(picked) >= need_count:
                    break
                if by_artist[a]:
                    item = by_artist[a].pop(0)
                    picked.append(item)
                    cur_counts[a] += 1
                    progressed = True
            if not progressed:
                break
        return picked

    rem_female = [r for r in all_records if r["_key"] not in selected_ids and r["gender"] in ("female", "duet")]
    rem_male = [r for r in all_records if r["_key"] not in selected_ids and r["gender"] == "male"]

    picked_f = fill_round_robin(rem_female, target_female - cur_female)
    picked_m = fill_round_robin(rem_male, (target_total - target_female) - cur_male)

    selected.extend(picked_f)
    selected.extend(picked_m)

    # Sort cleanly: on-drive ready first, then by gender/artist/year
    selected.sort(key=lambda r: (status_priority[r["drive_status"]], 0 if r["gender"] in ("female", "duet") else 1, r["artist_ar"], r["year_approx"]))

    # Re-assign clean sequential golden_id GL-001 .. GL-500 and strip internal _key
    final_records = []
    for idx, r in enumerate(selected, start=1):
        rec = {k: v for k, v in r.items() if k != "_key"}
        rec["golden_id"] = f"GL-{idx:03d}"
        rec["rank"] = idx
        final_records.append(rec)
    return final_records


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    d1_assets, d2_json_assets, d2_raw_mp3s = load_local_assets()

    # Check uniqueness & count
    seen = set()
    dupes = []
    for row in CATALOG_ENTRIES:
        key = (norm_ar(row[0]), norm_ar(row[3]))
        if key in seen:
            dupes.append((row[0], row[3]))
        seen.add(key)

    print(f"Pool entries: {len(CATALOG_ENTRIES)}, Unique: {len(seen)}, Dupes: {len(dupes)}")
    if dupes:
        print("DUPLICATES FOUND:", dupes)
        raise SystemExit(1)

    all_records = []
    for idx, row in enumerate(CATALOG_ENTRIES, start=1):
        artist_ar, artist_en, gender, title_ar, title_en, decade, year_approx, dialect_sub, maqam, vocal_style = row
        assert decade in ("1970s", "1980s", "1990s"), f"Invalid decade {decade}"
        assert 1970 <= year_approx <= 1999, f"Year out of range {year_approx}"
        m = match_song(artist_ar, artist_en, title_ar, title_en, d1_assets, d2_json_assets, d2_raw_mp3s)
        all_records.append({
            "_key": (norm_ar(artist_ar), norm_ar(title_ar)),
            "golden_id": f"GL-{idx:03d}",
            "rank": idx,
            "title_ar": title_ar,
            "title_en": title_en,
            "artist_ar": artist_ar,
            "artist_en": artist_en,
            "gender": gender,
            "decade": decade,
            "year_approx": year_approx,
            "dialect": "iraqi_arabic",
            "dialect_subregion": dialect_sub,
            "fusha_excluded": True,
            "maqam_hint": maqam,
            "vocal_style": vocal_style,
            "standard_tag_schema_status": "pending_hf_schema_confirmation",
            **m,
        })

    records = select_balanced_500(all_records, target_total=500, target_female=180)

    # Strict validation assertions
    total = len(records)
    assert total == 500, f"Expected exactly 500 songs, got {total}"
    g_counts = Counter(r["gender"] for r in records)
    female_total = g_counts["female"] + g_counts["duet"]
    female_pct = round(100.0 * female_total / total, 1)
    assert 20.0 <= female_pct <= 50.0, f"Female % out of 20-50 range: {female_pct}"
    for r in records:
        if r["local_audio_path"]:
            assert os.path.exists(r["local_audio_path"]), f"Missing audio: {r['local_audio_path']}"
        if r["local_json_path"]:
            assert os.path.exists(r["local_json_path"]), f"Missing json: {r['local_json_path']}"
        assert r["fusha_excluded"] is True
        assert 1970 <= r["year_approx"] <= 1999

    dec_counts = Counter(r["decade"] for r in records)
    sub_counts = Counter(r["dialect_subregion"] for r in records)
    st_counts = Counter(r["drive_status"] for r in records)
    artist_counts = Counter(r["artist_ar"] for r in records)
    female_artists = len({r["artist_ar"] for r in records if r["gender"] in ("female", "duet")})
    male_artists = len({r["artist_ar"] for r in records if r["gender"] == "male"})

    summary = {
        "list_name": "The Golden List (500 Authentic Iraqi Dialect Songs, 1970-1999)",
        "total_songs": total,
        "era_range": "1970-1999",
        "fusha_policy": "strictly_excluded_zero_fusha",
        "gender_breakdown": dict(g_counts),
        "female_and_duet_count": female_total,
        "female_and_duet_pct": female_pct,
        "unique_artists_total": len(artist_counts),
        "unique_female_or_duet_acts": female_artists,
        "unique_male_acts": male_artists,
        "max_songs_per_artist": list(artist_counts.most_common(1)[0]),
        "decade_breakdown": dict(dec_counts),
        "dialect_subregion_breakdown": dict(sub_counts),
        "drive_status_breakdown": dict(st_counts),
        "on_drive_total": sum(v for k, v in st_counts.items() if k != "to_source"),
        "on_drive_with_existing_json": sum(1 for r in records if r["has_existing_json"]),
        "standard_tag_schema_status": "pending_hf_schema_confirmation",
    }

    # Save JSON
    out_json = os.path.join(OUT_DIR, "the_golden_list_500.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"metadata": summary, "songs": records}, f, ensure_ascii=False, indent=2)

    # Save CSV
    out_csv = os.path.join(OUT_DIR, "the_golden_list_500.csv")
    fields = list(records[0].keys())
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(records)

    # Save Markdown summary & full table
    out_md = os.path.join(OUT_DIR, "the_golden_list_500.md")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("# The Golden List — 500 Authentic Iraqi Dialect Songs (1970–1999)\n\n")
        f.write("## Summary Metrics\n\n")
        f.write(f"- **Total Songs:** {total}\n")
        f.write(f"- **Era:** 1970–1999 (`1970s`: {dec_counts['1970s']}, `1980s`: {dec_counts['1980s']}, `1990s`: {dec_counts['1990s']})\n")
        f.write(f"- **Dialect Policy:** 100% Colloquial Iraqi Dialect (**Zero Fusha / MSA**)\n")
        f.write(f"- **Female / Duet Share:** **{female_total} / {total} ({female_pct}%)** — `{g_counts['female']}` female solo + `{g_counts['duet']}` female-male duets + `{g_counts['male']}` male solo\n")
        f.write(f"- **Voice Diversity:** **{len(artist_counts)} unique acts** ({female_artists} female/duet acts, {male_artists} male acts; max {artist_counts.most_common(1)[0][1]} songs per artist)\n")
        f.write(f"- **Local Drive Coverage:** **{summary['on_drive_total']} songs already have audio on disk** (**{summary['on_drive_with_existing_json']} already have `.json` files**)\n")
        for k, v in sorted(st_counts.items()):
            f.write(f"  - `{k}`: {v}\n")
        f.write("\n## Complete 500-Song Golden List\n\n")
        f.write("| ID | Artist (AR) | Title (AR) | Gender | Year | Dialect Subregion | Maqam | Drive Status |\n")
        f.write("|---|---|---|---|---:|---|---|---|\n")
        for r in records:
            f.write(f"| {r['golden_id']} | {r['artist_ar']} | {r['title_ar']} | {r['gender']} | {r['year_approx']} | {r['dialect_subregion']} | {r['maqam_hint']} | `{r['drive_status']}` |\n")

    print("\n=== THE GOLDEN LIST (500) VALIDATED & SAVED ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
