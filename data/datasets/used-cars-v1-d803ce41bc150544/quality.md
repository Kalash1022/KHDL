# Báo cáo chất lượng dữ liệu xe cũ

Dataset: `used-cars-v1-d803ce41bc150544`

- Quan sát đầu vào: 1023
- Mẫu xe cũ 4–9 chỗ được giữ: 719
- Quan sát bị loại: 304
- Nhóm tin riêng biệt: 719

## Lý do loại

Một quan sát có thể có nhiều lý do; tổng số lý do có thể lớn hơn số quan sát bị loại.

| Lý do | Số quan sát |
| --- | ---: |
| duplicate_listing | 32 |
| not_used | 259 |
| seats_out_of_scope | 22 |

## Cờ cần rà soát trên mẫu được giữ

| Cờ | Số mẫu |
| --- | ---: |
| older_vehicle_low_mileage | 54 |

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
| seller_type | 197 | 27.4% |
| posted_at | 0 | 0.0% |
| url | 0 | 0.0% |
| image | 0 | 0.0% |
| crawl_time | 0 | 0.0% |
| condition | 0 | 0.0% |
| seats | 0 | 0.0% |
| engine_capacity_l | 29 | 4.0% |
| trim | 1 | 0.1% |

## Độ phủ: source

| Giá trị | Số mẫu |
| --- | ---: |
| bonbanh | 719 |

## Độ phủ: brand

| Giá trị | Số mẫu |
| --- | ---: |
| Audi | 7 |
| BMW | 30 |
| Bentley | 7 |
| Chevrolet | 4 |
| Ford | 64 |
| Geely | 1 |
| Honda | 28 |
| Hyundai | 57 |
| Isuzu | 1 |
| Jeep | 1 |
| Kia | 52 |
| Land Rover | 15 |
| Lexus | 40 |
| Lincoln | 1 |
| Lynk & Co | 3 |
| MG | 6 |
| Maserati | 1 |
| Mazda | 43 |
| Mercedes Benz | 118 |
| Mini | 7 |
| Mitsubishi | 28 |
| Nissan | 13 |
| Peugeot | 3 |
| Porsche | 16 |
| Suzuki | 8 |
| Toyota | 118 |
| VinFast | 39 |
| Volkswagen | 5 |
| Volvo | 3 |

## Độ phủ: model

| Giá trị | Số mẫu |
| --- | ---: |
| 01 | 2 |
| 06 | 1 |
| 2 | 1 |
| 2008 | 1 |
| 3 | 16 |
| 3 Series | 14 |
| 3008 | 2 |
| 4 Runner | 1 |
| 4 Series | 2 |
| 5 | 3 |
| 5 Series | 2 |
| 6 | 4 |
| 7 Series | 7 |
| A6 | 1 |
| A7 | 1 |
| AMG GT | 1 |
| Accent | 9 |
| Almera | 1 |
| Alphard | 2 |
| Attrage | 3 |
| Aveo | 1 |
| BR V | 1 |
| BT50 | 1 |
| Bentayga | 2 |
| Brio | 1 |
| C class | 25 |
| CRV | 11 |
| CX 30 | 1 |
| CX3 | 1 |
| CX5 | 14 |
| CX8 | 5 |
| Camry | 16 |
| Carnival | 17 |
| Cayenne | 7 |
| Cerato | 1 |
| City | 3 |
| Civic | 10 |
| Clubman | 1 |
| Colorado | 1 |
| Coolray | 1 |
| Cooper | 6 |
| Corolla Cross | 5 |
| Corolla altis | 7 |
| Creta | 5 |
| Cruze | 2 |
| Custin | 3 |
| Defender | 1 |
| E class | 15 |
| EQB | 2 |
| EQS | 1 |
| ES | 2 |
| EcoSport | 8 |
| Elantra | 6 |
| Everest | 14 |
| Explorer | 4 |
| Fadil | 8 |
| Fiesta | 1 |
| Flying Spur | 3 |
| Focus | 2 |
| Fortuner | 14 |
| G class | 4 |
| G50 | 2 |
| GL | 3 |
| GLC | 32 |
| GLE Class | 4 |
| GLK Class | 1 |
| GLS | 7 |
| GX | 6 |
| Grand livina | 1 |
| Grand vitara | 1 |
| Highlander | 1 |
| Hilux | 2 |
| IS | 1 |
| Innova | 19 |
| Jazz | 2 |
| Jimny | 1 |
| K3 | 1 |
| K5 | 2 |
| Khác | 1 |
| LM | 1 |
| LX | 19 |
| Land Cruiser | 16 |
| Levante | 1 |
| Lux A 2.0 | 6 |
| Lux SA 2.0 | 2 |
| ML Class | 1 |
| MU-X | 1 |
| Macan | 8 |
| Morning | 5 |
| Mulsanne | 2 |
| NX | 1 |
| Navara | 3 |
| Navigator | 1 |
| Optima | 1 |
| Outlander | 3 |
| Outlander Sport | 1 |
| Pajero Sport | 3 |
| Panamera | 1 |
| Prado | 7 |
| President | 1 |
| Q2 | 1 |
| Q5 | 1 |
| Q7 | 1 |
| Q8 | 1 |
| Qashqai | 1 |
| RX | 10 |
| Raize | 3 |
| Range Rover | 9 |
| Range Rover Sport | 3 |
| Range Rover Velar | 2 |
| Ranger | 33 |
| Rush | 1 |
| S class | 17 |
| SantaFe | 17 |
| Sedona | 5 |
| Seltos | 4 |
| Sonet | 5 |
| Sorento | 3 |
| Spectra | 1 |
| Sportage | 6 |
| Stargazer | 1 |
| Swift | 3 |
| TT | 1 |
| Teana | 2 |
| Teramont X | 3 |
| Terra | 3 |
| Tourneo | 2 |
| Triton | 4 |
| Tucson | 9 |
| V class | 3 |
| VF3 | 6 |
| VF5 | 5 |
| VF6 | 3 |
| VF7 | 1 |
| VF8 | 7 |
| Veloz | 5 |
| Venza | 1 |
| Verna | 1 |
| Viloran | 2 |
| Vios | 11 |
| Vito | 2 |
| Wigo | 2 |
| Wrangler | 1 |
| X trail | 2 |
| X3 | 2 |
| X5 | 2 |
| X6 | 1 |
| XC60 | 2 |
| XC90 | 1 |
| XL7 | 3 |
| Xforce | 2 |
| Xpander | 11 |
| Yaris | 2 |
| Yaris Cross | 3 |
| ZS | 1 |
| Zinger | 1 |
| i10 | 5 |
| i30 | 1 |

## Độ phủ: year

| Giá trị | Số mẫu |
| --- | ---: |
| 1995 | 1 |
| 2001 | 1 |
| 2004 | 1 |
| 2005 | 1 |
| 2006 | 1 |
| 2007 | 3 |
| 2008 | 3 |
| 2009 | 9 |
| 2010 | 10 |
| 2011 | 15 |
| 2012 | 6 |
| 2013 | 8 |
| 2014 | 19 |
| 2015 | 26 |
| 2016 | 43 |
| 2017 | 33 |
| 2018 | 50 |
| 2019 | 64 |
| 2020 | 47 |
| 2021 | 68 |
| 2022 | 90 |
| 2023 | 69 |
| 2024 | 72 |
| 2025 | 69 |
| 2026 | 10 |

## Độ phủ: location

| Giá trị | Số mẫu |
| --- | ---: |
| An Giang | 5 |
| Bình Dương | 16 |
| Bình Thuận | 1 |
| Bắc Ninh | 5 |
| Cần Thơ | 2 |
| Gia Lai | 2 |
| Hà Nội | 427 |
| Hưng Yên | 1 |
| Hải Dương | 1 |
| Hải Phòng | 8 |
| Long An | 1 |
| Lào Cai | 1 |
| Lâm Đồng | 6 |
| Lạng Sơn | 1 |
| Nam Định | 2 |
| Nghệ An | 2 |
| Ninh Bình | 1 |
| Quảng Bình | 1 |
| Quảng Nam | 2 |
| Quảng Ninh | 3 |
| TP Hồ Chí Minh | 220 |
| Thanh Hóa | 1 |
| Thái Bình | 2 |
| Đà Nẵng | 4 |
| Đăk Lăk | 4 |

## Độ phủ: body_type

| Giá trị | Số mẫu |
| --- | ---: |
| bán tải / pickup | 44 |
| convertible/cabriolet | 2 |
| coupe | 2 |
| crossover | 51 |
| hatchback | 46 |
| sedan | 198 |
| suv | 336 |
| van/minivan | 40 |

## Độ phủ: seats

| Giá trị | Số mẫu |
| --- | ---: |
| 4 | 26 |
| 5 | 471 |
| 6 | 1 |
| 7 | 186 |
| 8 | 35 |

## Độ phủ: fuel

| Giá trị | Số mẫu |
| --- | ---: |
| diesel | 105 |
| electric | 27 |
| gasoline | 563 |
| hybrid | 24 |

## Độ phủ: seller_type

| Giá trị | Số mẫu |
| --- | ---: |
| dealer | 522 |
| unknown | 197 |

## Giới hạn

- Dataset preparation only: no model has been trained or evaluated.
- Groups identify source/listing IDs; cross-listing vehicle matching is not implemented.
- Data-quality summaries are not evidence of model accuracy or market coverage.
- Electric engine capacity is not applicable, although its CSV cell is empty.
