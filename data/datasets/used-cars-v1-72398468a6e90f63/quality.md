# Báo cáo chất lượng dữ liệu xe cũ

Dataset: `used-cars-v1-72398468a6e90f63`

- Quan sát đầu vào: 90
- Mẫu xe cũ 4–9 chỗ được giữ: 0
- Quan sát bị loại: 90
- Nhóm tin riêng biệt: 0

## Lý do loại

Một quan sát có thể có nhiều lý do; tổng số lý do có thể lớn hơn số quan sát bị loại.

| Lý do | Số quan sát |
| --- | ---: |
| not_used | 8 |
| seats_unknown | 90 |

## Cờ cần rà soát trên mẫu được giữ

| Cờ | Số mẫu |
| --- | ---: |

`older_vehicle_low_mileage`: tuổi xe >= 2 và kilomet < 1.000. Giữ nguyên giá trị nguồn, không tự nhân kilomet.

## Dữ liệu thiếu trong tập được giữ

| Trường | Số thiếu | Tỷ lệ |
| --- | ---: | ---: |
| source | 0 | N/A |
| listing_id | 0 | N/A |
| title | 0 | N/A |
| brand | 0 | N/A |
| model | 0 | N/A |
| year | 0 | N/A |
| price | 0 | N/A |
| mileage | 0 | N/A |
| fuel | 0 | N/A |
| transmission | 0 | N/A |
| body_type | 0 | N/A |
| origin | 0 | N/A |
| location | 0 | N/A |
| seller_type | 0 | N/A |
| posted_at | 0 | N/A |
| url | 0 | N/A |
| image | 0 | N/A |
| crawl_time | 0 | N/A |
| condition | 0 | N/A |
| seats | 0 | N/A |
| engine_capacity_l | 0 | N/A |
| trim | 0 | N/A |

## Độ phủ: source

| Giá trị | Số mẫu |
| --- | ---: |

## Độ phủ: brand

| Giá trị | Số mẫu |
| --- | ---: |

## Độ phủ: model

| Giá trị | Số mẫu |
| --- | ---: |

## Độ phủ: year

| Giá trị | Số mẫu |
| --- | ---: |

## Độ phủ: location

| Giá trị | Số mẫu |
| --- | ---: |

## Độ phủ: body_type

| Giá trị | Số mẫu |
| --- | ---: |

## Độ phủ: seats

| Giá trị | Số mẫu |
| --- | ---: |

## Độ phủ: fuel

| Giá trị | Số mẫu |
| --- | ---: |

## Độ phủ: seller_type

| Giá trị | Số mẫu |
| --- | ---: |

## Giới hạn

- Dataset preparation only: no model has been trained or evaluated.
- Groups identify source/listing IDs; cross-listing vehicle matching is not implemented.
- Data-quality summaries are not evidence of model accuracy or market coverage.
- Electric engine capacity is not applicable, although its CSV cell is empty.
