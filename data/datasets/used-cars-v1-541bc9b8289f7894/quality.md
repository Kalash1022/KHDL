# Báo cáo chất lượng dữ liệu xe cũ

Dataset: `used-cars-v1-541bc9b8289f7894`

- Quan sát đầu vào: 90
- Mẫu xe cũ 4–9 chỗ được giữ: 75
- Quan sát bị loại: 15
- Nhóm tin riêng biệt: 75

## Lý do loại

Một quan sát có thể có nhiều lý do; tổng số lý do có thể lớn hơn số quan sát bị loại.

| Lý do | Số quan sát |
| --- | ---: |
| not_used | 8 |
| seats_unknown | 7 |

## Cờ cần rà soát trên mẫu được giữ

| Cờ | Số mẫu |
| --- | ---: |
| older_vehicle_low_mileage | 9 |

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
| mileage | 1 | 1.3% |
| fuel | 0 | 0.0% |
| transmission | 0 | 0.0% |
| body_type | 17 | 22.7% |
| origin | 0 | 0.0% |
| location | 0 | 0.0% |
| seller_type | 27 | 36.0% |
| posted_at | 0 | 0.0% |
| url | 0 | 0.0% |
| image | 0 | 0.0% |
| crawl_time | 0 | 0.0% |
| condition | 0 | 0.0% |
| seats | 0 | 0.0% |
| engine_capacity_l | 75 | 100.0% |
| trim | 75 | 100.0% |

## Độ phủ: source

| Giá trị | Số mẫu |
| --- | ---: |
| chotot | 75 |

## Độ phủ: brand

| Giá trị | Số mẫu |
| --- | ---: |
| Audi | 2 |
| BMW | 2 |
| Chery | 1 |
| Chevrolet | 2 |
| Ford | 8 |
| Honda | 1 |
| Hyundai | 3 |
| Kia | 6 |
| Lexus | 2 |
| Mazda | 2 |
| Mercedes Benz | 4 |
| Mitsubishi | 10 |
| Nissan | 1 |
| Ssangyong | 1 |
| Suzuki | 5 |
| Toyota | 18 |
| VinFast | 6 |
| Volvo | 1 |

## Độ phủ: model

| Giá trị | Số mẫu |
| --- | ---: |
| 2 | 1 |
| 3 Series | 1 |
| A4 | 1 |
| Attrage | 3 |
| BR-V | 1 |
| CLA Class | 1 |
| CX 5 | 1 |
| Camry | 2 |
| Captiva | 1 |
| Ciaz | 1 |
| Corolla Altis | 1 |
| Corolla Cross | 1 |
| Destinator | 1 |
| Dòng khác | 1 |
| Ertiga | 1 |
| Fadil | 1 |
| Forte | 1 |
| GLC Class | 1 |
| GS | 1 |
| GX | 1 |
| Grandis | 1 |
| Innova | 6 |
| Innova Cross | 1 |
| Land Cruiser Prado | 1 |
| Laser | 2 |
| Lux A2.0 | 1 |
| M Class | 1 |
| Maybach | 1 |
| Morning | 1 |
| Musso | 1 |
| Mustang | 1 |
| Navara | 1 |
| Pajero | 1 |
| Q7 | 1 |
| QQ3 | 1 |
| Ranger | 4 |
| Santa Fe | 1 |
| Sedona | 1 |
| Seltos | 1 |
| Sienna | 1 |
| Soluto | 1 |
| Spark | 1 |
| Sportage | 1 |
| Starex | 1 |
| Stargazer | 1 |
| Super Carry Van | 2 |
| Territory | 1 |
| VF3 | 2 |
| VF5 Plus | 1 |
| VF7 | 1 |
| Vios | 2 |
| XC90 | 1 |
| XL 7 | 1 |
| Xpander | 2 |
| Yaris | 3 |
| Zinger | 2 |

## Độ phủ: year

| Giá trị | Số mẫu |
| --- | ---: |
| 1999 | 2 |
| 2004 | 2 |
| 2005 | 2 |
| 2006 | 1 |
| 2007 | 1 |
| 2008 | 2 |
| 2009 | 7 |
| 2010 | 1 |
| 2011 | 2 |
| 2012 | 2 |
| 2014 | 6 |
| 2015 | 5 |
| 2016 | 3 |
| 2017 | 2 |
| 2018 | 5 |
| 2019 | 6 |
| 2020 | 2 |
| 2021 | 4 |
| 2022 | 6 |
| 2023 | 2 |
| 2024 | 3 |
| 2025 | 5 |
| 2026 | 4 |

## Độ phủ: location

| Giá trị | Số mẫu |
| --- | ---: |
| An Giang | 2 |
| Bà Rịa - Vũng Tàu | 1 |
| Bình Dương | 6 |
| Bình Thuận | 1 |
| Bắc Ninh | 1 |
| Gia Lai | 1 |
| Hà Nội | 9 |
| Khánh Hòa | 1 |
| Lâm Đồng | 1 |
| Nghệ An | 1 |
| Quảng Ngãi | 1 |
| TP Hồ Chí Minh | 40 |
| Đà Nẵng | 2 |
| Đắk Lắk | 1 |
| Đắk Nông | 1 |
| Đồng Nai | 4 |
| Đồng Tháp | 2 |

## Độ phủ: body_type

| Giá trị | Số mẫu |
| --- | ---: |
| coupe (2 cửa) | 1 |
| hatchback | 6 |
| minivan (mpv) | 10 |
| pickup | 5 |
| sedan | 18 |
| suv | 18 |
| unknown | 17 |

## Độ phủ: seats

| Giá trị | Số mẫu |
| --- | ---: |
| 4 | 5 |
| 5 | 41 |
| 7 | 22 |
| 8 | 5 |
| 9 | 2 |

## Độ phủ: fuel

| Giá trị | Số mẫu |
| --- | ---: |
| diesel | 6 |
| electric | 4 |
| gasoline | 63 |
| hybrid | 2 |

## Độ phủ: seller_type

| Giá trị | Số mẫu |
| --- | ---: |
| dealer | 48 |
| unknown | 27 |

## Giới hạn

- Dataset preparation only: no model has been trained or evaluated.
- Groups identify source/listing IDs; cross-listing vehicle matching is not implemented.
- Data-quality summaries are not evidence of model accuracy or market coverage.
- Electric engine capacity is not applicable, although its CSV cell is empty.
