# Báo cáo chất lượng dữ liệu xe cũ

Dataset: `used-cars-v1-cefc90b244c173b6`

- Quan sát đầu vào: 64501
- Mẫu xe cũ 4–9 chỗ được giữ: 48664
- Quan sát bị loại: 15837
- Nhóm tin riêng biệt: 48664

## Lý do loại

Một quan sát có thể có nhiều lý do; tổng số lý do có thể lớn hơn số quan sát bị loại.

| Lý do | Số quan sát |
| --- | ---: |
| invalid_record | 78 |
| not_used | 8185 |
| price_needs_review | 49 |
| seats_out_of_scope | 1734 |
| seats_unknown | 6334 |

## Cờ cần rà soát trên mẫu được giữ

| Cờ | Số mẫu |
| --- | ---: |
| description_ambiguous_engine_capacity_l | 2 |
| description_ambiguous_fuel | 118 |
| description_ambiguous_mileage | 39 |
| description_ambiguous_seats | 68 |
| description_ambiguous_transmission | 24 |
| description_ambiguous_year | 6 |
| description_conflict_engine_capacity_l | 32 |
| description_conflict_fuel | 344 |
| description_conflict_mileage | 1900 |
| description_conflict_seats | 508 |
| description_conflict_transmission | 217 |
| description_conflict_year | 212 |
| description_suspicious_engine_capacity_l | 4 |
| mileage_high_review | 112 |
| mileage_zero_unverified | 4550 |
| older_vehicle_low_mileage | 5681 |
| price_ambiguous_description | 35 |
| price_conflict_description | 692 |
| price_damaged_vehicle | 1 |
| price_low_review | 524 |
| price_out_of_range_low | 1 |

## Kilomet cho EDA

Giữ kilomet nguồn; số 0 chưa xác minh, số mâu thuẫn và các trường hợp cần rà soát không được đưa vào thống kê kilomet. Ước lượng trung vị được lưu riêng, không thay kilomet nguồn.

| Trạng thái | Số tin |
| --- | ---: |
| conflict | 1900 |
| high_annual_review | 104 |
| high_young_review | 8 |
| low_review | 1182 |
| missing | 4 |
| observed | 36184 |
| observed_young | 4732 |
| zero_unverified | 4550 |

Số tin có kilomet ước lượng riêng: 2827.

`older_vehicle_low_mileage`: tuổi xe >= 2 và kilomet < 1.000. Giữ nguyên giá trị nguồn, không tự nhân kilomet.

## Bổ sung từ mô tả

Chỉ bổ sung trường thiếu từ thông tin rõ nghĩa. Kilomet 0 của xe cũ có thể được bổ sung từ mô tả có đơn vị rõ ràng. Giá trị dương có sẵn được giữ khi mâu thuẫn.
Chi tiết từng phép bổ sung và mâu thuẫn: `description_audit.csv` (nếu phiên bản có).

| Trường | Số tin được bổ sung |
| --- | ---: |
| engine_capacity_l | 921 |
| mileage | 660 |
| seats | 253 |
| transmission | 1 |
| year | 2 |

## Dữ liệu thiếu trong tập được giữ

| Trường | Số thiếu | Tỷ lệ |
| --- | ---: | ---: |
| source | 0 | 0.0% |
| listing_id | 0 | 0.0% |
| title | 0 | 0.0% |
| brand | 0 | 0.0% |
| model | 0 | 0.0% |
| year | 0 | 0.0% |
| price | 0 | 0.0% |
| mileage | 4 | 0.0% |
| fuel | 0 | 0.0% |
| transmission | 3 | 0.0% |
| body_type | 4383 | 9.0% |
| origin | 137 | 0.3% |
| location | 0 | 0.0% |
| seller_type | 23491 | 48.3% |
| posted_at | 0 | 0.0% |
| url | 0 | 0.0% |
| image | 9 | 0.0% |
| crawl_time | 0 | 0.0% |
| condition | 0 | 0.0% |
| seats | 0 | 0.0% |
| engine_capacity_l | 26470 | 54.4% |
| trim | 22205 | 45.6% |

## Độ phủ: source

| Giá trị | Số mẫu |
| --- | ---: |
| bonbanh | 22143 |
| chotot | 20275 |
| oto | 6246 |

## Độ phủ: brand

| Giá trị | Số mẫu |
| --- | ---: |
| Acura | 19 |
| Aion | 1 |
| Alfa Romeo | 1 |
| Asia | 4 |
| Aston Martin | 3 |
| Audi | 405 |
| BAIC | 1 |
| BMW | 1080 |
| BYD | 55 |
| Baic | 8 |
| Bentley | 71 |
| Bestune | 1 |
| Cadillac | 26 |
| Changan | 1 |
| Chery | 10 |
| Chevrolet | 1112 |
| Chrysler | 5 |
| Citroen | 5 |
| Daewoo | 311 |
| Daihatsu | 17 |
| Dodge | 3 |
| Dongben | 5 |
| Dongfeng | 6 |
| Fiat | 22 |
| Ford | 4766 |
| GAC | 7 |
| GMC | 1 |
| Gaz | 1 |
| Geely | 24 |
| Haima | 6 |
| Hãng khác | 30 |
| Honda | 1978 |
| Hummer | 1 |
| Hyundai | 4777 |
| Hãng khác | 1 |
| Infiniti | 18 |
| Isuzu | 167 |
| Jaecoo | 6 |
| Jaguar | 43 |
| Jeep | 53 |
| Kenbo | 1 |
| Kia | 4600 |
| Lada | 1 |
| Lamborghini | 4 |
| Land Rover | 451 |
| Lexus | 1361 |
| Lifan | 3 |
| Lincoln | 6 |
| Luxgen | 15 |
| Lynk & Co | 18 |
| Lynk&Co | 4 |
| MG | 384 |
| MINI | 18 |
| Maserati | 25 |
| Maybach | 4 |
| Mazda | 2798 |
| Mekong | 8 |
| Mercedes Benz | 4537 |
| Mini | 123 |
| Mitsubishi | 3298 |
| Nissan | 541 |
| Omoda | 17 |
| Peugeot | 493 |
| Porsche | 619 |
| Proton | 1 |
| RAM | 3 |
| Renault | 5 |
| Rolls Royce | 34 |
| Rolls-Royce | 6 |
| SYM | 5 |
| Samsung | 5 |
| Scion | 2 |
| Skoda | 23 |
| Ssangyong | 22 |
| Subaru | 88 |
| Suzuki | 710 |
| Teraco | 1 |
| Toyota | 10042 |
| UAZ | 1 |
| VinFast | 2720 |
| Volkswagen | 398 |
| Volvo | 201 |
| Wuling | 10 |
| Zotye | 7 |

## Độ phủ: model

| Giá trị | Số mẫu |
| --- | ---: |
| 01 | 7 |
| 06 | 12 |
| 08 | 2 |
| 1 Series | 21 |
| 1.116 | 1 |
| 118i | 1 |
| 1500 | 3 |
| 2 | 203 |
| 2 Series | 15 |
| 2008 | 83 |
| 208 | 4 |
| 3 | 726 |
| 3 Series | 288 |
| 3008 | 165 |
| 300C | 4 |
| 307 | 1 |
| 320i | 47 |
| 323 | 12 |
| 330i | 1 |
| 4 Runner | 9 |
| 4 Series | 61 |
| 405 | 1 |
| 408 | 37 |
| 430i | 16 |
| 5 | 89 |
| 5 Door | 2 |
| 5 Series | 136 |
| 500 | 3 |
| 5008 | 107 |
| 508 | 8 |
| 520i | 16 |
| 523i | 1 |
| 528i | 6 |
| 530i | 4 |
| 6 | 182 |
| 6 Series | 4 |
| 620 | 3 |
| 626 | 18 |
| 7 | 1 |
| 7 Series | 103 |
| 730Li | 11 |
| 735i | 4 |
| 740Li | 2 |
| 7X | 1 |
| 8 Series | 1 |
| 86 | 1 |
| 911 | 9 |
| A Class | 4 |
| A class | 13 |
| A1 | 10 |
| A2 | 2 |
| A3 | 4 |
| A35 | 1 |
| A4 | 55 |
| A5 | 16 |
| A6 | 49 |
| A7 | 12 |
| A7 Sportback | 1 |
| A8 | 9 |
| A8L | 7 |
| AMG | 8 |
| AMG CLA 45 | 1 |
| AMG G63 | 11 |
| AMG GLB 35 | 3 |
| AMG GLE 53 | 3 |
| AMG GT | 9 |
| AMG GT 53 | 3 |
| APV | 3 |
| Accent | 739 |
| Accord | 58 |
| Acononline | 1 |
| Albea | 5 |
| Allion | 1 |
| Almera | 40 |
| Alphard | 66 |
| Altima | 2 |
| Atto 3 | 7 |
| Attrage | 449 |
| Avante | 56 |
| Avanza | 54 |
| Avanza Premio | 113 |
| Aveo | 153 |
| Aygo | 9 |
| Azera | 1 |
| B class | 1 |
| BR V | 29 |
| BR-V | 51 |
| BT 50 | 59 |
| BT-50 | 18 |
| BT50 | 74 |
| Beetle | 9 |
| Beijing X7 | 9 |
| Bentayga | 7 |
| Bingo | 4 |
| Bluebird | 5 |
| Brio | 82 |
| C Class | 343 |
| C class | 603 |
| C180 | 8 |
| C200 | 86 |
| C230 | 1 |
| C250 | 30 |
| C300 | 79 |
| C43 | 14 |
| C5 | 17 |
| CD5 | 11 |
| CJ | 2 |
| CL | 1 |
| CLA 200 | 3 |
| CLA 250 | 4 |
| CLA Class | 21 |
| CLA class | 22 |
| CLK 300 | 1 |
| CLK Class | 1 |
| CLS 350 | 1 |
| CLS Class | 1 |
| CLS class | 5 |
| CR V | 221 |
| CR-V | 124 |
| CRV | 322 |
| CX 3 | 19 |
| CX 30 | 41 |
| CX 5 | 236 |
| CX 8 | 135 |
| CX 9 | 3 |
| CX-3 | 8 |
| CX-30 | 29 |
| CX-5 | 168 |
| CX-8 | 67 |
| CX-9 | 2 |
| CX3 | 31 |
| CX5 | 362 |
| CX8 | 178 |
| CX9 | 2 |
| Camaro | 4 |
| Camry | 1131 |
| Captiva | 166 |
| Carens | 237 |
| Carnival | 887 |
| Cayenne | 180 |
| Cayman | 1 |
| Cefiro | 1 |
| Celerio | 31 |
| Centennial | 1 |
| Cerato | 394 |
| Cerato Koup | 7 |
| Cherokee | 2 |
| Chevyvan | 1 |
| Ciaz | 23 |
| Citivan | 6 |
| City | 464 |
| Civic | 440 |
| Clarus | 1 |
| Click | 4 |
| Clubman | 11 |
| Colorado | 137 |
| Continental | 13 |
| Convertible | 5 |
| Coolray | 7 |
| Cooper | 73 |
| Cooper S | 45 |
| Corolla | 43 |
| Corolla Altis | 262 |
| Corolla Cross | 498 |
| Corolla altis | 181 |
| Corona | 11 |
| Countryman | 5 |
| County | 1 |
| Cressida | 9 |
| Creta | 179 |
| Crosstrek | 2 |
| Crown | 12 |
| Cruze | 191 |
| Cullinan | 7 |
| Custin | 179 |
| D-Max | 13 |
| DB X30 | 3 |
| DB11 | 3 |
| DS3 | 5 |
| Defender | 18 |
| Destinator | 42 |
| Discovery | 6 |
| Discovery Sport | 13 |
| Dmax | 50 |
| Doblo | 3 |
| Dolphin | 1 |
| Dòng khác | 382 |
| E Class | 151 |
| E Pace | 1 |
| E Vitara | 1 |
| E class | 348 |
| E-tron GT | 1 |
| E180 | 10 |
| E200 | 52 |
| E250 | 5 |
| E280 | 1 |
| E300 | 29 |
| EC VAN | 3 |
| EC40 | 7 |
| EQB | 9 |
| EQE | 1 |
| EQS | 27 |
| EQS SUV | 1 |
| ES | 127 |
| ES 250 | 21 |
| ES 300h | 2 |
| EX | 1 |
| EX5 | 1 |
| EXR | 1 |
| EcoSport | 326 |
| Elantra | 271 |
| Eon | 2 |
| Eos | 2 |
| Equus | 3 |
| Ertiga | 188 |
| Escalade | 25 |
| Escape | 129 |
| Everest | 1387 |
| Explorer | 135 |
| F 150 | 4 |
| F-150 | 2 |
| F-Pace | 7 |
| F-Pace Prestigate | 1 |
| F0 | 4 |
| F150 | 6 |
| Fadil | 321 |
| Fiat 5008 | 1 |
| Fiesta | 93 |
| Fj Cruiser | 3 |
| Fj cruiser | 4 |
| Fluence | 1 |
| Flying Spur | 37 |
| Focus | 210 |
| Forester | 70 |
| Forte | 50 |
| Fortuner | 1552 |
| Freelander | 4 |
| Fronx | 8 |
| G Class | 4 |
| G class | 48 |
| G37 | 1 |
| G50 | 20 |
| G580 EQ | 2 |
| G63 | 1 |
| GL | 29 |
| GL 500 | 1 |
| GL 550 | 2 |
| GL Class | 19 |
| GLA 200 | 2 |
| GLA 250 | 3 |
| GLA Class | 13 |
| GLA class | 12 |
| GLB | 27 |
| GLB 200 | 13 |
| GLB 35 | 1 |
| GLC | 888 |
| GLC 200 | 84 |
| GLC 250 | 27 |
| GLC 300 | 133 |
| GLC Class | 97 |
| GLE 450 | 9 |
| GLE 53 | 2 |
| GLE Class | 47 |
| GLK 220 | 1 |
| GLK 250 | 1 |
| GLK 280 | 2 |
| GLK 300 | 1 |
| GLK Class | 43 |
| GLS | 169 |
| GLS 400 | 3 |
| GLS 450 | 23 |
| GLS 600 | 1 |
| GLS Class | 16 |
| GS | 15 |
| GS 300 | 1 |
| GS8 | 1 |
| GT | 1 |
| GT Coupe | 1 |
| GT53 | 2 |
| GX | 98 |
| GX 460 | 14 |
| GX 470 | 1 |
| Genesis | 8 |
| Gentra | 68 |
| GentraX | 4 |
| Getz | 67 |
| Ghibli | 3 |
| Ghost | 18 |
| Gladiator | 1 |
| Gold | 1 |
| Golf | 7 |
| GranCabrio | 1 |
| Grand Caravan | 1 |
| Grand Cheroke | 1 |
| Grand Cherokee | 1 |
| Grand Livina | 8 |
| Grand Starex | 67 |
| Grand Voyager | 1 |
| Grand cherokee | 1 |
| Grand i10 | 445 |
| Grand livina | 5 |
| Grand vitara | 9 |
| Grandis | 83 |
| Granvia | 2 |
| Grecale | 3 |
| H 1 | 1 |
| H2 | 1 |
| HR-V | 64 |
| HRV | 68 |
| HS | 31 |
| Han | 5 |
| Herio Green | 3 |
| Hi Lander | 1 |
| Hi lander | 33 |
| Hiace | 54 |
| Highlander | 10 |
| Hilux | 167 |
| Hongguang Mini EV | 2 |
| Huge | 1 |
| IQ | 3 |
| IS | 18 |
| IS 300 | 1 |
| Imax | 1 |
| Innova | 1942 |
| Innova Cross | 113 |
| Ioniq 5 | 2 |
| J7 | 5 |
| J7 PHEV | 1 |
| Jaecoo J7 | 2 |
| Jazz | 35 |
| Jetta | 1 |
| Jimny | 7 |
| Jolie | 105 |
| Journey | 2 |
| Juke | 5 |
| K3 | 233 |
| K5 | 66 |
| Khác | 3 |
| Kicks | 35 |
| Kodiaq | 1 |
| Kona | 187 |
| Kushaq | 8 |
| Kyron | 1 |
| L300 | 1 |
| LM | 35 |
| LM 300h | 2 |
| LM500h | 1 |
| LS | 52 |
| LS 500 | 4 |
| LS 600 | 1 |
| LUX A2.0 | 33 |
| LUX SA2.0 | 19 |
| LX | 295 |
| LX 570 | 37 |
| LX 600 | 17 |
| LX570 | 1 |
| Lacetti | 105 |
| Lancer | 25 |
| Land Cruiser | 363 |
| Land Cruiser LC300 | 9 |
| Land Cruiser Prado | 71 |
| Lanos | 31 |
| Laser | 55 |
| Latitude | 1 |
| Legacy | 2 |
| Leganza | 2 |
| Levante | 17 |
| Libero | 1 |
| Limo Green | 120 |
| Liteace | 1 |
| Livina | 6 |
| Lux A 2.0 | 131 |
| Lux A2.0 | 130 |
| Lux SA 2.0 | 130 |
| Lux SA2.0 | 80 |
| Lynk & Co 06 | 1 |
| M Class | 1 |
| M3 | 3 |
| M4 | 5 |
| M6 | 10 |
| M6 Pro | 1 |
| M7 | 7 |
| M8 | 4 |
| MB | 5 |
| MB 100 | 1 |
| MDX | 12 |
| MG 5 | 18 |
| MG4 | 49 |
| MG5 | 76 |
| MG7 | 2 |
| MGZS | 23 |
| ML 350 | 2 |
| ML Class | 9 |
| MPV | 1 |
| MPV 7 | 15 |
| MU-X | 25 |
| Macan | 286 |
| Magnus | 9 |
| Matiz | 89 |
| Maxima | 1 |
| Maybach | 23 |
| Maybach GLS 450 | 1 |
| Maybach GLS 480 | 10 |
| Maybach GLS 600 | 1 |
| Maybach S400 | 3 |
| Maybach S450 | 35 |
| Mazda 2 | 25 |
| Mazda 3 | 139 |
| Mazda 6 | 42 |
| Megane | 2 |
| Mini EV | 2 |
| Mini EV LV2 | 1 |
| Minio Green | 18 |
| Mirage | 38 |
| Mondeo | 38 |
| Monjaro | 16 |
| Morning | 869 |
| Mu X | 25 |
| Mulsanne | 14 |
| Murano | 3 |
| Musso | 4 |
| Mustang | 19 |
| Mustang Mach-E | 2 |
| NX | 63 |
| NX 200T | 3 |
| NX 300 | 3 |
| NX 350 | 1 |
| Navara | 193 |
| Navigator | 5 |
| Nerio Green | 1 |
| New Beetle | 14 |
| NewMG5 | 3 |
| Nubira | 24 |
| Odyssey | 14 |
| Omoda C5 | 2 |
| Opirus | 1 |
| Optima | 23 |
| Orlando | 27 |
| Outback | 7 |
| Outlander | 245 |
| Outlander Sport | 6 |
| Pajero | 78 |
| Pajero Sport | 203 |
| Palisade | 37 |
| Panamera | 135 |
| Passat | 15 |
| Patrol | 2 |
| Peugeot 2008 | 14 |
| Peugeot 208 | 1 |
| Peugeot 3008 | 39 |
| Peugeot 408 | 12 |
| Peugeot 5008 | 17 |
| Phantom | 13 |
| Picanto | 21 |
| Pick up | 5 |
| Pilot | 2 |
| Polo | 23 |
| Porsche 911 | 1 |
| Prado | 201 |
| Prelude | 1 |
| Premacy | 12 |
| Premio | 3 |
| President | 6 |
| Previa | 3 |
| Pride | 18 |
| Prius | 1 |
| Pronto | 3 |
| Publica | 1 |
| Punto | 1 |
| Q2 | 13 |
| Q3 | 30 |
| Q45 | 1 |
| Q5 | 95 |
| Q7 | 55 |
| Q8 | 22 |
| QKR | 1 |
| QM5 | 1 |
| QQ3 | 3 |
| QX60 | 7 |
| QX70 | 1 |
| QX80 | 7 |
| Qashqai | 3 |
| Quattro | 1 |
| Quattroporte | 1 |
| R Class | 4 |
| R class | 3 |
| RAV4 | 20 |
| RC | 2 |
| RDX | 1 |
| RX | 463 |
| RX 200T | 1 |
| RX 300 | 19 |
| RX 350 | 49 |
| RX 350L | 2 |
| RX 350h | 7 |
| RX 400 | 1 |
| RX 450h | 1 |
| RX 500h | 1 |
| RX5 | 15 |
| Raize | 226 |
| Range Rover | 270 |
| Range Rover Evoque | 69 |
| Range Rover Sport | 40 |
| Range Rover Velar | 26 |
| Range Rover Vogue | 1 |
| Ranger | 1834 |
| Rasheen | 1 |
| Ray | 4 |
| Rexton | 4 |
| Rio | 81 |
| Rogue | 4 |
| Rondo | 96 |
| Routan | 2 |
| Rush | 74 |
| S Class | 97 |
| S class | 480 |
| S400 | 8 |
| S450 | 62 |
| S450L | 26 |
| S5 | 1 |
| S500 | 1 |
| S500L | 1 |
| S60 | 2 |
| S63 | 4 |
| S90 | 26 |
| SC | 2 |
| SL Class | 1 |
| SM3 | 3 |
| SM5 | 1 |
| SRM 868 | 1 |
| SRM X30 | 1 |
| SRX | 1 |
| Santa Fe | 503 |
| SantaFe | 510 |
| Savana | 1 |
| Savrin | 1 |
| Scirocco | 11 |
| Seal | 11 |
| Seal 5 | 5 |
| Sealion 6 | 8 |
| Sealion 8 | 2 |
| Sedona | 378 |
| Seltos | 244 |
| Sentra | 1 |
| Sharan | 5 |
| Siena | 7 |
| Sienna | 92 |
| Slavia | 9 |
| Solati | 1 |
| Soluto | 148 |
| Sonata | 33 |
| Sonet | 254 |
| Sorento | 384 |
| Soul | 6 |
| Spark | 276 |
| Spectra | 18 |
| Sportage | 158 |
| Sprinter | 32 |
| Starex | 64 |
| Stargazer | 260 |
| Stavic | 4 |
| Sunny | 47 |
| Super Carry Van | 11 |
| Swift | 145 |
| T-Cross | 11 |
| T300 | 3 |
| T700 | 1 |
| TSX | 2 |
| TT | 24 |
| Tacoma | 1 |
| Taycan | 7 |
| Teana | 31 |
| Tempra | 1 |
| Tera-V | 1 |
| Teramont | 59 |
| Teramont President | 1 |
| Teramont X | 26 |
| Terios | 5 |
| Terra | 59 |
| Terracan | 3 |
| Terrano | 9 |
| Territory | 295 |
| Tiguan | 36 |
| Tiguan Allspace | 1 |
| Tiida | 5 |
| Tivoli | 4 |
| Touareg | 14 |
| Tourneo | 66 |
| Trailblazer | 73 |
| Trajet | 1 |
| Transit | 98 |
| Traveller | 3 |
| Trax | 6 |
| Tribeca | 4 |
| Tribute | 1 |
| Triton | 340 |
| Trooper | 6 |
| Tucson | 554 |
| Tundra | 2 |
| U7 | 8 |
| Urus | 4 |
| V Class | 19 |
| V class | 33 |
| V220 | 1 |
| V250 | 8 |
| V300 | 1 |
| V5 | 3 |
| VF 3 | 34 |
| VF MPV 7 | 7 |
| VF MPV7 | 1 |
| VF e34 | 23 |
| VF2 | 14 |
| VF3 | 409 |
| VF5 | 170 |
| VF5 Plus | 76 |
| VF6 | 211 |
| VF7 | 107 |
| VF8 | 440 |
| VF8 Lux | 1 |
| VF9 | 151 |
| VFe34 | 18 |
| Van | 1 |
| Vaneo | 1 |
| Veloster | 13 |
| Veloz | 201 |
| Veloz Cross | 301 |
| Venue | 43 |
| Venza | 60 |
| Veracruz | 3 |
| Verna | 11 |
| Vesta | 1 |
| Viloran | 161 |
| Vios | 1281 |
| Vista | 1 |
| Vitara | 26 |
| Vito | 8 |
| Vivant | 27 |
| WRX | 2 |
| Wagon R+ | 3 |
| Wigo | 308 |
| Windstar | 1 |
| Wish | 1 |
| Wraith | 2 |
| Wrangler | 41 |
| X Trail | 31 |
| X trail | 40 |
| X1 | 12 |
| X2 | 2 |
| X3 | 74 |
| X4 | 27 |
| X5 | 68 |
| X6 | 57 |
| X7 | 49 |
| XC40 | 9 |
| XC60 | 119 |
| XC90 | 38 |
| XE | 2 |
| XF | 22 |
| XG | 2 |
| XJ series | 10 |
| XL 7 | 150 |
| XL 7 Hybrid | 6 |
| XL7 | 85 |
| XLV | 3 |
| XV | 1 |
| Xb | 1 |
| Xd | 1 |
| Xe cổ | 1 |
| Xforce | 198 |
| Xiaoma | 1 |
| Xpander | 1230 |
| Xpander Cross | 210 |
| Y Plus | 1 |
| Yaris | 272 |
| Yaris Cross | 147 |
| Z8 | 1 |
| ZDX | 3 |
| ZS | 53 |
| Zace | 120 |
| Zinger | 23 |
| i10 | 428 |
| i20 | 35 |
| i30 | 53 |
| i8 | 10 |
| iX | 1 |
| mu-X | 5 |

## Độ phủ: year

| Giá trị | Số mẫu |
| --- | ---: |
| 1954 | 1 |
| 1964 | 1 |
| 1982 | 2 |
| 1984 | 3 |
| 1986 | 3 |
| 1987 | 7 |
| 1988 | 5 |
| 1989 | 20 |
| 1990 | 17 |
| 1991 | 5 |
| 1992 | 17 |
| 1993 | 20 |
| 1994 | 11 |
| 1995 | 25 |
| 1996 | 17 |
| 1997 | 23 |
| 1998 | 26 |
| 1999 | 27 |
| 2000 | 46 |
| 2001 | 81 |
| 2002 | 115 |
| 2003 | 238 |
| 2004 | 295 |
| 2005 | 345 |
| 2006 | 269 |
| 2007 | 584 |
| 2008 | 829 |
| 2009 | 1037 |
| 2010 | 952 |
| 2011 | 835 |
| 2012 | 551 |
| 2013 | 751 |
| 2014 | 1268 |
| 2015 | 1687 |
| 2016 | 2549 |
| 2017 | 2186 |
| 2018 | 3025 |
| 2019 | 3981 |
| 2020 | 3329 |
| 2021 | 4148 |
| 2022 | 5634 |
| 2023 | 4103 |
| 2024 | 4405 |
| 2025 | 4069 |
| 2026 | 1122 |

## Độ phủ: location

| Giá trị | Số mẫu |
| --- | ---: |
| An Giang | 263 |
| Ba Đình - Hà Nội | 8 |
| Biên Hòa - Đồng Nai | 4 |
| Buôn Ma Thuột - Đắk Lắk | 1 |
| Buôn Đôn - Đắk Lắk | 1 |
| Bà Rịa - Bà Rịa Vũng Tàu | 1 |
| Bà Rịa - Vũng Tàu | 242 |
| Bà Rịa Vũng Tàu | 158 |
| Bình Chánh - Tp.HCM | 1 |
| Bình Dương | 1967 |
| Bình Giang - Hải Dương | 2 |
| Bình Lục - Hà Nam | 1 |
| Bình Phước | 236 |
| Bình Thuận | 84 |
| Bình Thạnh - Tp.HCM | 28 |
| Bình Thủy - Cần Thơ | 1 |
| Bình Tân - Tp.HCM | 31 |
| Bình Định | 98 |
| Bù Gia Mập - Bình Phước | 1 |
| Bù Đăng - Bình Phước | 1 |
| Bạc Liêu | 21 |
| Bảo Lộc - Lâm Đồng | 49 |
| Bắc Giang | 106 |
| Bắc Giang - Bắc Giang | 1 |
| Bắc Kạn | 4 |
| Bắc Ninh | 183 |
| Bắc Ninh - Bắc Ninh | 1 |
| Bắc Từ Liêm - Hà Nội | 189 |
| Bến Cát - Bình Dương | 16 |
| Bến Lức - Long An | 1 |
| Bến Tre | 44 |
| Bỉm Sơn - Thanh Hóa | 1 |
| Bố Trạch - Quảng Bình | 2 |
| Cam Lộ - Quảng Trị | 1 |
| Cam Ranh - Khánh Hòa | 1 |
| Can Lộc - Hà Tĩnh | 9 |
| Cao Bằng | 9 |
| Cao Phong - Hòa Bình | 1 |
| Châu Thành - Tiền Giang | 15 |
| Châu Thành - Đồng Tháp | 1 |
| Chương Mỹ - Hà Nội | 4 |
| Chợ Mới - An Giang | 1 |
| Cà Mau | 43 |
| Cà Mau - Cà Mau | 1 |
| Cần Thơ | 965 |
| Cầu Giấy - Hà Nội | 1289 |
| Cẩm Xuyên - Hà Tĩnh | 1 |
| Củ Chi - Tp.HCM | 2 |
| Duy Tiên - Hà Nam | 1 |
| Dĩ An - Bình Dương | 9 |
| Gia Bình - Bắc Ninh | 1 |
| Gia Lai | 404 |
| Gia Lâm - Hà Nội | 1 |
| Gio Linh - Quảng Trị | 1 |
| Gò Vấp - Tp.HCM | 41 |
| Hai Bà Trưng - Hà Nội | 13 |
| Hiệp Hòa - Bắc Giang | 2 |
| Hoa Lư - Ninh Bình | 1 |
| Hoài Đức - Hà Nội | 20 |
| Hoàn Kiếm - Hà Nội | 2 |
| Hoàng Mai - Hà Nội | 197 |
| Hoằng Hóa - Thanh Hóa | 3 |
| Huyện Cao Lãnh - Đồng Tháp | 1 |
| Hà Giang | 48 |
| Hà Nam | 47 |
| Hà Nội | 13991 |
| Hà Trung - Thanh Hóa | 4 |
| Hà Tĩnh | 131 |
| Hà Tĩnh - Hà Tĩnh | 6 |
| Hà Đông - Hà Nội | 126 |
| Hòa Bình | 39 |
| Hòa Bình - Hòa Bình | 2 |
| Hòa Thành - Tây Ninh | 3 |
| Hóc Môn - Tp.HCM | 27 |
| Hưng Yên | 119 |
| Hương Sơn - Hà Tĩnh | 2 |
| Hướng Hóa - Quảng Trị | 1 |
| Hạ Hòa - Phú Thọ | 3 |
| Hạ Long - Quảng Ninh | 6 |
| Hải An - Hải Phòng | 1 |
| Hải Châu - Đà Nẵng | 2 |
| Hải Dương | 170 |
| Hải Dương - Hải Dương | 1 |
| Hải Phòng | 886 |
| Hậu Giang | 42 |
| Hậu Lộc - Thanh Hóa | 2 |
| Hồng Bàng - Hải Phòng | 2 |
| Khoái Châu - Hưng Yên | 125 |
| Khánh Hòa | 254 |
| Kiên Giang | 85 |
| Kon Tum | 42 |
| Lai Châu | 2 |
| Liên Chiểu - Đà Nẵng | 4 |
| Long An | 162 |
| Long Biên - Hà Nội | 235 |
| Long Thành - Đồng Nai | 6 |
| Long Xuyên - An Giang | 2 |
| Lào Cai | 45 |
| Lâm Đồng | 473 |
| Lê Chân - Hải Phòng | 4 |
| Lương Tài - Bắc Ninh | 1 |
| Lạng Sơn | 22 |
| Lạng Sơn - Lạng Sơn | 1 |
| Lệ Thủy - Quảng Bình | 11 |
| Minh Hóa - Quảng Bình | 2 |
| Mê Linh - Hà Nội | 4 |
| Nam Từ Liêm - Hà Nội | 154 |
| Nam Định | 129 |
| Nam Định - Nam Định | 2 |
| Nghi Xuân - Hà Tĩnh | 1 |
| Nghệ An | 420 |
| Ngô Quyền - Hải Phòng | 1 |
| Ngũ Hành Sơn - Đà Nẵng | 2 |
| Nha Trang - Khánh Hòa | 3 |
| Nhà Bè - Tp.HCM | 1 |
| Ninh Bình | 106 |
| Ninh Bình - Ninh Bình | 1 |
| Ninh Thuận | 24 |
| Núi Thành - Quảng Nam | 1 |
| Phan Thiết - Bình Thuận | 1 |
| Phú Lộc - Thừa Thiên Huế | 1 |
| Phú Mỹ - Bà Rịa Vũng Tàu | 1 |
| Phú Nhuận - Tp.HCM | 1 |
| Phú Thọ | 348 |
| Phú Thọ - Phú Thọ | 1 |
| Phú Yên | 61 |
| Phúc Thọ - Hà Nội | 1 |
| Phủ Lý - Hà Nam | 1 |
| Plei Ku - Gia Lai | 36 |
| Quy Nhơn - Bình Định | 1 |
| Quảng Bình | 69 |
| Quảng Nam | 125 |
| Quảng Ngãi | 66 |
| Quảng Ngãi - Quảng Ngãi | 3 |
| Quảng Ninh | 233 |
| Quảng Ninh - Quảng Bình | 5 |
| Quảng Trạch - Quảng Bình | 2 |
| Quảng Trị | 29 |
| Quảng Trị - Quảng Trị | 1 |
| Quảng Xương - Thanh Hóa | 1 |
| Quận 1 - Tp.HCM | 3 |
| Quận 10 - Tp.HCM | 32 |
| Quận 11 - Tp.HCM | 2 |
| Quận 12 - Tp.HCM | 15 |
| Quận 2 - Tp.HCM | 129 |
| Quận 3 - Tp.HCM | 3 |
| Quận 4 - Tp.HCM | 2 |
| Quận 6 - Tp.HCM | 12 |
| Quận 7 - Tp.HCM | 714 |
| Quận 8 - Tp.HCM | 23 |
| Quận 9 - Tp.HCM | 58 |
| Rạch Giá - Kiên Giang | 1 |
| Sa Đéc - Đồng Tháp | 2 |
| Sóc Sơn - Hà Nội | 16 |
| Sóc Trăng | 25 |
| Sông Hinh - Phú Yên | 1 |
| Sơn La | 30 |
| Sơn La - Sơn La | 1 |
| Sơn Trà - Đà Nẵng | 2 |
| TP Hồ Chí Minh | 14812 |
| Thanh Hóa | 300 |
| Thanh Hóa - Thanh Hóa | 4 |
| Thanh Khê - Đà Nẵng | 1 |
| Thanh Xuân - Hà Nội | 163 |
| Thuận An - Bình Dương | 26 |
| Thái Bình | 138 |
| Thái Bình - Thái Bình | 1 |
| Thái Nguyên | 201 |
| Thái Nguyên - Thái Nguyên | 2 |
| Thạch Hà - Hà Tĩnh | 1 |
| Thạch Thành - Thanh Hóa | 2 |
| Thạch Thất - Hà Nội | 1 |
| Thọ Xuân - Thanh Hóa | 1 |
| Thống Nhất - Đồng Nai | 1 |
| Thủ Dầu Một - Bình Dương | 4 |
| Thủ Đức - Tp.HCM | 255 |
| Thủy Nguyên - Hải Phòng | 3 |
| Thừa Thiên Huế | 154 |
| Tiền Giang | 152 |
| Tp.HCM | 676 |
| Triệu Sơn - Thanh Hóa | 1 |
| Trà Vinh | 34 |
| Tuy Hòa - Phú Yên | 2 |
| Tuyên Quang | 39 |
| Tuyên Quang - Tuyên Quang | 1 |
| Tân An - Long An | 1 |
| Tân Biên - Tây Ninh | 1 |
| Tân Bình - Tp.HCM | 20 |
| Tân Kỳ - Nghệ An | 1 |
| Tân Phú - Tp.HCM | 60 |
| Tân Phú - Đồng Nai | 2 |
| Tây Hồ - Hà Nội | 25 |
| Tây Ninh | 240 |
| Tĩnh Gia - Thanh Hóa | 5 |
| Từ Sơn - Bắc Ninh | 5 |
| Vinh - Nghệ An | 30 |
| Việt Trì - Phú Thọ | 3 |
| Vĩnh Long | 81 |
| Vĩnh Lộc - Thanh Hóa | 1 |
| Vĩnh Phúc | 178 |
| Vũ Quang - Hà Tĩnh | 2 |
| Vũng Tàu - Bà Rịa Vũng Tàu | 2 |
| Yên Bái | 33 |
| Ân Thi - Hưng Yên | 4 |
| Đa Krông - Quảng Trị | 1 |
| Đan Phượng - Hà Nội | 8 |
| Điện Biên | 25 |
| Điện Bàn - Quảng Nam | 1 |
| Đoan Hùng - Phú Thọ | 34 |
| Đà Lạt - Lâm Đồng | 1 |
| Đà Nẵng | 1271 |
| Đông Anh - Hà Nội | 22 |
| Đông Hà - Quảng Trị | 1 |
| Đông Sơn - Thanh Hóa | 15 |
| Đăk Lăk | 732 |
| Đăk Nông | 26 |
| Đắk Lắk | 606 |
| Đắk Nông | 50 |
| Đống Đa - Hà Nội | 25 |
| Đồ Sơn - Hải Phòng | 2 |
| Đồng Hới - Quảng Bình | 4 |
| Đồng Nai | 1200 |
| Đồng Phú - Bình Phước | 1 |
| Đồng Tháp | 72 |
| Đồng Xoài - Bình Phước | 61 |
| Đức Thọ - Hà Tĩnh | 6 |

## Độ phủ: body_type

| Giá trị | Số mẫu |
| --- | ---: |
| convertible | 17 |
| convertible/cabriolet | 73 |
| coupe | 145 |
| coupe (2 cửa) | 40 |
| crossover | 1964 |
| hatchback | 3583 |
| kiểu dáng khác | 118 |
| mpv | 2826 |
| mui trần | 26 |
| pickup | 2886 |
| sedan | 12498 |
| sport car | 6 |
| suv | 18453 |
| unknown | 4383 |
| van | 342 |
| van/minivan | 1296 |
| wagon | 5 |
| xe tải | 3 |

## Độ phủ: seats

| Giá trị | Số mẫu |
| --- | ---: |
| 4 | 1531 |
| 5 | 30241 |
| 6 | 517 |
| 7 | 13990 |
| 8 | 2178 |
| 9 | 207 |

## Độ phủ: fuel

| Giá trị | Số mẫu |
| --- | ---: |
| diesel | 7865 |
| electric | 1965 |
| gasoline | 37729 |
| hybrid | 1105 |

## Độ phủ: seller_type

| Giá trị | Số mẫu |
| --- | ---: |
| dealer | 25173 |
| unknown | 23491 |

## Rà soát giá

Ngưỡng rà soát: dưới 10 triệu hoặc trên 100 tỷ VND; đây là chính sách kiểm tra, không phải giới hạn giá thị trường.
Giá ngoài ngưỡng chỉ được sửa khi mô tả ghi rõ một giá bán tổng phù hợp. Giá chưa xác minh được loại khỏi tập phân tích và giữ trong excluded.csv.
Xe hỏng/bán xác giá thấp được giữ và gắn cờ; giá xe sang cao trong ngưỡng không tự bị hạ xuống.
Chi tiết giá trước/sau, bằng chứng và lý do: price_audit.csv.

| Cờ giá | Số quan sát |
| --- | ---: |
| price_ambiguous_description | 81 |
| price_conflict_description | 964 |
| price_corrected_from_description | 3 |
| price_damaged_vehicle | 1 |
| price_low_review | 743 |
| price_non_sale_listing | 5 |
| price_out_of_range_low | 50 |

## Giới hạn

- Dataset preparation only: no model has been trained or evaluated.
- Groups identify source/listing IDs; cross-listing vehicle matching is not implemented.
- Data-quality summaries are not evidence of model accuracy or market coverage.
- Electric engine capacity is not applicable, although its CSV cell is empty.
