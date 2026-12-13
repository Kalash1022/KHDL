# Báo cáo chất lượng dữ liệu xe cũ

Dataset: `used-cars-v1-671a57231cb3703e`

- Quan sát đầu vào: 24
- Mẫu xe cũ 4–9 chỗ được giữ: 13
- Quan sát bị loại: 11
- Nhóm tin riêng biệt: 13

## Lý do loại

Một quan sát có thể có nhiều lý do; tổng số lý do có thể lớn hơn số quan sát bị loại.

| Lý do | Số quan sát |
| --- | ---: |
| not_used | 5 |
| seats_out_of_scope | 2 |
| seats_unknown | 5 |

## Cờ cần rà soát trên mẫu được giữ

| Cờ | Số mẫu |
| --- | ---: |
| older_vehicle_low_mileage | 1 |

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
| body_type | 3 | 23.1% |
| origin | 0 | 0.0% |
| location | 0 | 0.0% |
| seller_type | 4 | 30.8% |
| posted_at | 0 | 0.0% |
| url | 0 | 0.0% |
| image | 0 | 0.0% |
| crawl_time | 0 | 0.0% |
| condition | 0 | 0.0% |
| seats | 0 | 0.0% |
| engine_capacity_l | 13 | 100.0% |
| trim | 13 | 100.0% |

## Độ phủ: source

| Giá trị | Số mẫu |
| --- | ---: |
| chotot | 13 |

## Độ phủ: brand

| Giá trị | Số mẫu |
| --- | ---: |
| Ford | 1 |
| Honda | 1 |
| Isuzu | 1 |
| Kia | 1 |
| Mazda | 1 |
| Mercedes Benz | 1 |
| Mitsubishi | 2 |
| Nissan | 1 |
| Toyota | 2 |
| VinFast | 2 |

## Độ phủ: model

| Giá trị | Số mẫu |
| --- | ---: |
| C Class | 1 |
| CR V | 1 |
| CX 5 | 1 |
| EcoSport | 1 |
| Fortuner | 1 |
| Lux A2.0 | 1 |
| Morning | 1 |
| Mu X | 1 |
| Terra | 1 |
| VF3 | 1 |
| Wigo | 1 |
| Xpander Cross | 2 |

## Độ phủ: year

| Giá trị | Số mẫu |
| --- | ---: |
| 2008 | 1 |
| 2015 | 1 |
| 2016 | 2 |
| 2019 | 2 |
| 2021 | 1 |
| 2022 | 1 |
| 2023 | 1 |
| 2024 | 1 |
| 2025 | 3 |

## Độ phủ: location

| Giá trị | Số mẫu |
| --- | ---: |
| Hà Nội | 1 |
| Khánh Hòa | 1 |
| Lâm Đồng | 1 |
| TP Hồ Chí Minh | 9 |
| Đắk Lắk | 1 |

## Độ phủ: body_type

| Giá trị | Số mẫu |
| --- | ---: |
| hatchback | 2 |
| minivan (mpv) | 1 |
| suv | 7 |
| unknown | 3 |

## Độ phủ: seats

| Giá trị | Số mẫu |
| --- | ---: |
| 4 | 2 |
| 5 | 6 |
| 7 | 5 |

## Độ phủ: fuel

| Giá trị | Số mẫu |
| --- | ---: |
| diesel | 2 |
| electric | 1 |
| gasoline | 10 |

## Độ phủ: seller_type

| Giá trị | Số mẫu |
| --- | ---: |
| dealer | 9 |
| unknown | 4 |

## Giới hạn

- Dataset preparation only: no model has been trained or evaluated.
- Groups identify source/listing IDs; cross-listing vehicle matching is not implemented.
- Data-quality summaries are not evidence of model accuracy or market coverage.
- Electric engine capacity is not applicable, although its CSV cell is empty.
