# Báo cáo chất lượng dữ liệu xe cũ

Dataset: `used-cars-v1-913f246bef94e58f`

- Quan sát đầu vào: 1801
- Mẫu xe cũ 4–9 chỗ được giữ: 1119
- Quan sát bị loại: 682
- Nhóm tin riêng biệt: 1119

## Lý do loại

Một quan sát có thể có nhiều lý do; tổng số lý do có thể lớn hơn số quan sát bị loại.

| Lý do | Số quan sát |
| --- | ---: |
| duplicate_listing | 204 |
| not_used | 356 |
| seats_out_of_scope | 40 |
| seats_unknown | 102 |

## Cờ cần rà soát trên mẫu được giữ

| Cờ | Số mẫu |
| --- | ---: |
| older_vehicle_low_mileage | 86 |

`older_vehicle_low_mileage`: tuổi xe >= 2 và kilomet < 1.000. Giữ nguyên giá trị nguồn, không tự nhân kilomet.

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
| mileage | 1 | 0.1% |
| fuel | 0 | 0.0% |
| transmission | 0 | 0.0% |
| body_type | 66 | 5.9% |
| origin | 0 | 0.0% |
| location | 0 | 0.0% |
| seller_type | 318 | 28.4% |
| posted_at | 0 | 0.0% |
| url | 0 | 0.0% |
| image | 0 | 0.0% |
| crawl_time | 0 | 0.0% |
| condition | 0 | 0.0% |
| seats | 0 | 0.0% |
| engine_capacity_l | 360 | 32.2% |
| trim | 330 | 29.5% |

## Độ phủ: source

| Giá trị | Số mẫu |
| --- | ---: |
| bonbanh | 790 |
| chotot | 329 |

## Độ phủ: brand

| Giá trị | Số mẫu |
| --- | ---: |
| Audi | 12 |
| BMW | 43 |
| BYD | 2 |
| Bentley | 8 |
| Chery | 2 |
| Chevrolet | 12 |
| Daewoo | 3 |
| Ford | 100 |
| Geely | 1 |
| Hãng khác | 1 |
| Honda | 42 |
| Hyundai | 85 |
| Infiniti | 1 |
| Isuzu | 2 |
| Jaguar | 1 |
| Jeep | 1 |
| Kia | 94 |
| Land Rover | 18 |
| Lexus | 48 |
| Lincoln | 1 |
| Lynk & Co | 3 |
| MG | 7 |
| Maserati | 1 |
| Mazda | 58 |
| Mercedes Benz | 151 |
| Mini | 7 |
| Mitsubishi | 63 |
| Nissan | 19 |
| Peugeot | 6 |
| Porsche | 24 |
| Ssangyong | 1 |
| Suzuki | 17 |
| Toyota | 211 |
| VinFast | 61 |
| Volkswagen | 8 |
| Volvo | 5 |

## Độ phủ: model

| Giá trị | Số mẫu |
| --- | ---: |
| 01 | 2 |
| 06 | 1 |
| 1 Series | 1 |
| 2 | 3 |
| 2008 | 2 |
| 3 | 20 |
| 3 Series | 21 |
| 3008 | 3 |
| 4 Runner | 1 |
| 4 Series | 2 |
| 408 | 1 |
| 5 | 3 |
| 5 Series | 4 |
| 6 | 5 |
| 7 Series | 7 |
| A4 | 2 |
| A6 | 1 |
| A7 | 2 |
| AMG GT | 2 |
| Accent | 10 |
| Almera | 1 |
| Alphard | 2 |
| Attrage | 8 |
| Avanza | 2 |
| Avanza Premio | 1 |
| Aveo | 1 |
| BR V | 1 |
| BR-V | 1 |
| BT 50 | 1 |
| BT50 | 1 |
| Bentayga | 2 |
| Brio | 1 |
| C Class | 6 |
| C class | 29 |
| CLA Class | 1 |
| CR V | 3 |
| CRV | 11 |
| CX 30 | 1 |
| CX 5 | 3 |
| CX 8 | 1 |
| CX-30 | 1 |
| CX3 | 1 |
| CX5 | 16 |
| CX8 | 5 |
| Camry | 27 |
| Captiva | 2 |
| Carens | 4 |
| Carnival | 24 |
| Cayenne | 8 |
| Cerato | 3 |
| Ciaz | 1 |
| City | 8 |
| Civic | 14 |
| Clubman | 1 |
| Colorado | 2 |
| Coolray | 1 |
| Cooper | 6 |
| Corolla Altis | 3 |
| Corolla Cross | 11 |
| Corolla altis | 7 |
| Creta | 8 |
| Cruze | 2 |
| Custin | 6 |
| Defender | 1 |
| Destinator | 1 |
| Dòng khác | 8 |
| E Class | 6 |
| E class | 16 |
| EQB | 2 |
| EQS | 1 |
| ES | 2 |
| EcoSport | 10 |
| Elantra | 7 |
| Ertiga | 1 |
| Escape | 1 |
| Everest | 21 |
| Explorer | 5 |
| F0 | 1 |
| Fadil | 12 |
| Fiesta | 1 |
| Flying Spur | 3 |
| Focus | 3 |
| Forte | 1 |
| Fortuner | 30 |
| Freelander | 1 |
| Fronx | 1 |
| G class | 4 |
| G50 | 2 |
| GL | 3 |
| GLC | 35 |
| GLC Class | 3 |
| GLE Class | 4 |
| GLK Class | 2 |
| GLS | 7 |
| GLS Class | 1 |
| GS | 1 |
| GX | 8 |
| Grand Starex | 1 |
| Grand livina | 1 |
| Grand vitara | 1 |
| Grandis | 3 |
| Han | 1 |
| Highlander | 1 |
| Hilux | 4 |
| IS | 2 |
| Innova | 44 |
| Innova Cross | 2 |
| Jazz | 3 |
| Jimny | 1 |
| Jolie | 1 |
| K3 | 2 |
| K5 | 2 |
| Khác | 1 |
| Kicks | 1 |
| Kona | 1 |
| LM | 1 |
| LX | 21 |
| Lacetti | 1 |
| Land Cruiser | 17 |
| Land Cruiser Prado | 1 |
| Laser | 2 |
| Levante | 1 |
| Lux A 2.0 | 6 |
| Lux A2.0 | 2 |
| Lux SA 2.0 | 2 |
| M Class | 1 |
| MG5 | 1 |
| ML Class | 1 |
| MU-X | 1 |
| Macan | 14 |
| Matiz | 2 |
| Maybach | 2 |
| Mirage | 1 |
| Morning | 14 |
| Mu X | 1 |
| Mulsanne | 3 |
| Musso | 1 |
| Mustang | 2 |
| NX | 1 |
| Navara | 5 |
| Navigator | 1 |
| Optima | 1 |
| Outlander | 7 |
| Outlander Sport | 1 |
| Pajero | 1 |
| Pajero Sport | 4 |
| Panamera | 2 |
| Prado | 7 |
| President | 1 |
| Q2 | 1 |
| Q3 | 1 |
| Q5 | 1 |
| Q7 | 2 |
| Q8 | 1 |
| QQ3 | 1 |
| QX80 | 1 |
| Qashqai | 1 |
| RX | 12 |
| Raize | 4 |
| Range Rover | 11 |
| Range Rover Sport | 3 |
| Range Rover Velar | 2 |
| Ranger | 49 |
| Rondo | 1 |
| Rush | 1 |
| S class | 17 |
| Santa Fe | 5 |
| SantaFe | 19 |
| Sedona | 10 |
| Seltos | 6 |
| Sienna | 1 |
| Soluto | 1 |
| Sonet | 8 |
| Sorento | 7 |
| Spark | 4 |
| Spectra | 1 |
| Sportage | 8 |
| Sprinter | 1 |
| Starex | 2 |
| Stargazer | 3 |
| Super Carry Van | 2 |
| Swift | 5 |
| TT | 1 |
| Teana | 2 |
| Teramont | 1 |
| Teramont X | 3 |
| Terra | 5 |
| Territory | 2 |
| Tourneo | 2 |
| Transit | 1 |
| Triton | 4 |
| Tucson | 11 |
| V Class | 1 |
| V class | 3 |
| VF3 | 12 |
| VF5 | 5 |
| VF5 Plus | 3 |
| VF6 | 4 |
| VF7 | 2 |
| VF8 | 9 |
| VFe34 | 1 |
| Veloster | 1 |
| Veloz | 6 |
| Veloz Cross | 3 |
| Venza | 2 |
| Verna | 1 |
| Viloran | 4 |
| Vios | 16 |
| Vito | 3 |
| Wigo | 5 |
| Wrangler | 1 |
| X trail | 2 |
| X3 | 2 |
| X4 | 1 |
| X5 | 2 |
| X6 | 2 |
| XC60 | 3 |
| XC90 | 2 |
| XJ series | 1 |
| XL 7 | 2 |
| XL7 | 3 |
| Xforce | 4 |
| Xpander | 23 |
| Xpander Cross | 2 |
| Yaris | 10 |
| Yaris Cross | 3 |
| ZS | 1 |
| Zinger | 3 |
| i10 | 8 |
| i30 | 2 |

## Độ phủ: year

| Giá trị | Số mẫu |
| --- | ---: |
| 1989 | 1 |
| 1990 | 1 |
| 1995 | 1 |
| 1999 | 3 |
| 2001 | 2 |
| 2002 | 1 |
| 2003 | 1 |
| 2004 | 5 |
| 2005 | 5 |
| 2006 | 3 |
| 2007 | 6 |
| 2008 | 11 |
| 2009 | 24 |
| 2010 | 18 |
| 2011 | 25 |
| 2012 | 17 |
| 2013 | 11 |
| 2014 | 40 |
| 2015 | 43 |
| 2016 | 61 |
| 2017 | 49 |
| 2018 | 77 |
| 2019 | 91 |
| 2020 | 65 |
| 2021 | 92 |
| 2022 | 138 |
| 2023 | 104 |
| 2024 | 109 |
| 2025 | 97 |
| 2026 | 18 |

## Độ phủ: location

| Giá trị | Số mẫu |
| --- | ---: |
| An Giang | 8 |
| Bà Rịa - Vũng Tàu | 3 |
| Bình Dương | 33 |
| Bình Phước | 1 |
| Bình Thuận | 2 |
| Bắc Giang | 2 |
| Bắc Ninh | 6 |
| Bến Tre | 1 |
| Cần Thơ | 8 |
| Gia Lai | 4 |
| Hà Nội | 504 |
| Hà Tĩnh | 1 |
| Hòa Bình | 1 |
| Hưng Yên | 3 |
| Hải Dương | 1 |
| Hải Phòng | 11 |
| Khánh Hòa | 4 |
| Long An | 2 |
| Lào Cai | 1 |
| Lâm Đồng | 10 |
| Lạng Sơn | 1 |
| Nam Định | 2 |
| Nghệ An | 4 |
| Ninh Bình | 3 |
| Phú Thọ | 1 |
| Phú Yên | 1 |
| Quảng Bình | 1 |
| Quảng Nam | 2 |
| Quảng Ngãi | 1 |
| Quảng Ninh | 5 |
| TP Hồ Chí Minh | 441 |
| Thanh Hóa | 4 |
| Thái Bình | 2 |
| Tiền Giang | 2 |
| Vĩnh Long | 1 |
| Đà Nẵng | 12 |
| Đăk Lăk | 6 |
| Đắk Lắk | 10 |
| Đắk Nông | 1 |
| Đồng Nai | 11 |
| Đồng Tháp | 2 |

## Độ phủ: body_type

| Giá trị | Số mẫu |
| --- | ---: |
| bán tải / pickup | 48 |
| convertible/cabriolet | 2 |
| coupe | 5 |
| coupe (2 cửa) | 1 |
| crossover | 55 |
| hatchback | 77 |
| kiểu dáng khác | 1 |
| minivan (mpv) | 48 |
| mui trần | 1 |
| pickup | 18 |
| sedan | 284 |
| suv | 463 |
| unknown | 66 |
| van | 7 |
| van/minivan | 43 |

## Độ phủ: seats

| Giá trị | Số mẫu |
| --- | ---: |
| 4 | 45 |
| 5 | 700 |
| 6 | 5 |
| 7 | 311 |
| 8 | 56 |
| 9 | 2 |

## Độ phủ: fuel

| Giá trị | Số mẫu |
| --- | ---: |
| diesel | 169 |
| electric | 43 |
| gasoline | 875 |
| hybrid | 32 |

## Độ phủ: seller_type

| Giá trị | Số mẫu |
| --- | ---: |
| dealer | 801 |
| unknown | 318 |

## Giới hạn

- Dataset preparation only: no model has been trained or evaluated.
- Groups identify source/listing IDs; cross-listing vehicle matching is not implemented.
- Data-quality summaries are not evidence of model accuracy or market coverage.
- Electric engine capacity is not applicable, although its CSV cell is empty.
