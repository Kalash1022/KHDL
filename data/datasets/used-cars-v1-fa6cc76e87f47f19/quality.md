# Báo cáo chất lượng dữ liệu xe cũ

Dataset: `used-cars-v1-fa6cc76e87f47f19`

- Quan sát đầu vào: 1687
- Mẫu xe cũ 4–9 chỗ được giữ: 790
- Quan sát bị loại: 897
- Nhóm tin riêng biệt: 790

## Lý do loại

Một quan sát có thể có nhiều lý do; tổng số lý do có thể lớn hơn số quan sát bị loại.

| Lý do | Số quan sát |
| --- | ---: |
| duplicate_listing | 33 |
| not_used | 343 |
| seats_out_of_scope | 24 |
| seats_unknown | 575 |

## Cờ cần rà soát trên mẫu được giữ

| Cờ | Số mẫu |
| --- | ---: |
| older_vehicle_low_mileage | 61 |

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
| mileage | 0 | 0.0% |
| fuel | 0 | 0.0% |
| transmission | 0 | 0.0% |
| body_type | 0 | 0.0% |
| origin | 0 | 0.0% |
| location | 0 | 0.0% |
| seller_type | 207 | 26.2% |
| posted_at | 0 | 0.0% |
| url | 0 | 0.0% |
| image | 0 | 0.0% |
| crawl_time | 0 | 0.0% |
| condition | 0 | 0.0% |
| seats | 0 | 0.0% |
| engine_capacity_l | 31 | 3.9% |
| trim | 1 | 0.1% |

## Độ phủ: source

| Giá trị | Số mẫu |
| --- | ---: |
| bonbanh | 790 |

## Độ phủ: brand

| Giá trị | Số mẫu |
| --- | ---: |
| Audi | 7 |
| BMW | 32 |
| Bentley | 7 |
| Chevrolet | 5 |
| Ford | 67 |
| Geely | 1 |
| Honda | 31 |
| Hyundai | 66 |
| Isuzu | 1 |
| Jeep | 1 |
| Kia | 60 |
| Land Rover | 15 |
| Lexus | 44 |
| Lincoln | 1 |
| Lynk & Co | 3 |
| MG | 6 |
| Maserati | 1 |
| Mazda | 47 |
| Mercedes Benz | 125 |
| Mini | 7 |
| Mitsubishi | 34 |
| Nissan | 14 |
| Peugeot | 4 |
| Porsche | 19 |
| Suzuki | 8 |
| Toyota | 131 |
| VinFast | 42 |
| Volkswagen | 7 |
| Volvo | 4 |

## Độ phủ: model

| Giá trị | Số mẫu |
| --- | ---: |
| 01 | 2 |
| 06 | 1 |
| 2 | 1 |
| 2008 | 2 |
| 3 | 18 |
| 3 Series | 16 |
| 3008 | 2 |
| 4 Runner | 1 |
| 4 Series | 2 |
| 5 | 3 |
| 5 Series | 2 |
| 6 | 4 |
| 7 Series | 7 |
| A6 | 1 |
| A7 | 1 |
| AMG GT | 2 |
| Accent | 9 |
| Almera | 1 |
| Alphard | 2 |
| Attrage | 4 |
| Avanza | 2 |
| Aveo | 1 |
| BR V | 1 |
| BT50 | 1 |
| Bentayga | 2 |
| Brio | 1 |
| C class | 29 |
| CRV | 11 |
| CX 30 | 1 |
| CX3 | 1 |
| CX5 | 16 |
| CX8 | 5 |
| Camry | 18 |
| Carens | 2 |
| Carnival | 18 |
| Cayenne | 7 |
| Cerato | 3 |
| City | 5 |
| Civic | 11 |
| Clubman | 1 |
| Colorado | 2 |
| Coolray | 1 |
| Cooper | 6 |
| Corolla Cross | 7 |
| Corolla altis | 7 |
| Creta | 5 |
| Cruze | 2 |
| Custin | 4 |
| Defender | 1 |
| E class | 16 |
| EQB | 2 |
| EQS | 1 |
| ES | 2 |
| EcoSport | 8 |
| Elantra | 6 |
| Everest | 14 |
| Explorer | 4 |
| Fadil | 9 |
| Fiesta | 1 |
| Flying Spur | 3 |
| Focus | 2 |
| Fortuner | 15 |
| G class | 4 |
| G50 | 2 |
| GL | 3 |
| GLC | 33 |
| GLE Class | 4 |
| GLK Class | 1 |
| GLS | 7 |
| GX | 7 |
| Grand livina | 1 |
| Grand vitara | 1 |
| Highlander | 1 |
| Hilux | 2 |
| IS | 1 |
| Innova | 20 |
| Jazz | 2 |
| Jimny | 1 |
| K3 | 1 |
| K5 | 2 |
| Khác | 1 |
| LM | 1 |
| LX | 21 |
| Land Cruiser | 17 |
| Levante | 1 |
| Lux A 2.0 | 6 |
| Lux SA 2.0 | 2 |
| ML Class | 1 |
| MU-X | 1 |
| Macan | 10 |
| Morning | 6 |
| Mulsanne | 2 |
| Mustang | 1 |
| NX | 1 |
| Navara | 4 |
| Navigator | 1 |
| Optima | 1 |
| Outlander | 6 |
| Outlander Sport | 1 |
| Pajero Sport | 3 |
| Panamera | 2 |
| Prado | 7 |
| President | 1 |
| Q2 | 1 |
| Q5 | 1 |
| Q7 | 1 |
| Q8 | 1 |
| Qashqai | 1 |
| RX | 11 |
| Raize | 3 |
| Range Rover | 9 |
| Range Rover Sport | 3 |
| Range Rover Velar | 2 |
| Ranger | 35 |
| Rush | 1 |
| S class | 17 |
| SantaFe | 19 |
| Sedona | 5 |
| Seltos | 4 |
| Sonet | 6 |
| Sorento | 4 |
| Spectra | 1 |
| Sportage | 6 |
| Stargazer | 1 |
| Swift | 3 |
| TT | 1 |
| Teana | 2 |
| Teramont | 1 |
| Teramont X | 3 |
| Terra | 3 |
| Tourneo | 2 |
| Triton | 4 |
| Tucson | 10 |
| V class | 3 |
| VF3 | 6 |
| VF5 | 5 |
| VF6 | 3 |
| VF7 | 1 |
| VF8 | 9 |
| Veloster | 1 |
| Veloz | 6 |
| Venza | 1 |
| Verna | 1 |
| Viloran | 3 |
| Vios | 11 |
| Vito | 2 |
| Wigo | 3 |
| Wrangler | 1 |
| X trail | 2 |
| X3 | 2 |
| X5 | 2 |
| X6 | 1 |
| XC60 | 3 |
| XC90 | 1 |
| XL7 | 3 |
| Xforce | 2 |
| Xpander | 13 |
| Yaris | 4 |
| Yaris Cross | 3 |
| ZS | 1 |
| Zinger | 1 |
| i10 | 8 |
| i30 | 2 |

## Độ phủ: year

| Giá trị | Số mẫu |
| --- | ---: |
| 1995 | 1 |
| 2001 | 1 |
| 2004 | 1 |
| 2005 | 1 |
| 2006 | 1 |
| 2007 | 3 |
| 2008 | 4 |
| 2009 | 9 |
| 2010 | 10 |
| 2011 | 17 |
| 2012 | 9 |
| 2013 | 8 |
| 2014 | 23 |
| 2015 | 27 |
| 2016 | 45 |
| 2017 | 35 |
| 2018 | 59 |
| 2019 | 67 |
| 2020 | 50 |
| 2021 | 70 |
| 2022 | 103 |
| 2023 | 77 |
| 2024 | 83 |
| 2025 | 76 |
| 2026 | 10 |

## Độ phủ: location

| Giá trị | Số mẫu |
| --- | ---: |
| An Giang | 5 |
| Bình Dương | 19 |
| Bình Thuận | 1 |
| Bắc Ninh | 5 |
| Cần Thơ | 2 |
| Gia Lai | 2 |
| Hà Nội | 470 |
| Hòa Bình | 1 |
| Hưng Yên | 2 |
| Hải Dương | 1 |
| Hải Phòng | 10 |
| Long An | 1 |
| Lào Cai | 1 |
| Lâm Đồng | 7 |
| Lạng Sơn | 1 |
| Nam Định | 2 |
| Nghệ An | 3 |
| Ninh Bình | 3 |
| Phú Thọ | 1 |
| Quảng Bình | 1 |
| Quảng Nam | 2 |
| Quảng Ninh | 5 |
| TP Hồ Chí Minh | 230 |
| Thanh Hóa | 1 |
| Thái Bình | 2 |
| Đà Nẵng | 5 |
| Đăk Lăk | 6 |
| Đồng Nai | 1 |

## Độ phủ: body_type

| Giá trị | Số mẫu |
| --- | ---: |
| bán tải / pickup | 48 |
| convertible/cabriolet | 2 |
| coupe | 5 |
| crossover | 55 |
| hatchback | 53 |
| sedan | 218 |
| suv | 366 |
| van/minivan | 43 |

## Độ phủ: seats

| Giá trị | Số mẫu |
| --- | ---: |
| 4 | 28 |
| 5 | 517 |
| 6 | 1 |
| 7 | 208 |
| 8 | 36 |

## Độ phủ: fuel

| Giá trị | Số mẫu |
| --- | ---: |
| diesel | 112 |
| electric | 29 |
| gasoline | 621 |
| hybrid | 28 |

## Độ phủ: seller_type

| Giá trị | Số mẫu |
| --- | ---: |
| dealer | 583 |
| unknown | 207 |

## Giới hạn

- Dataset preparation only: no model has been trained or evaluated.
- Groups identify source/listing IDs; cross-listing vehicle matching is not implemented.
- Data-quality summaries are not evidence of model accuracy or market coverage.
- Electric engine capacity is not applicable, although its CSV cell is empty.
