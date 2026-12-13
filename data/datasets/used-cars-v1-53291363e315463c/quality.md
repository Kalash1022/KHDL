# Báo cáo chất lượng dữ liệu xe cũ

Dataset: `used-cars-v1-53291363e315463c`

- Quan sát đầu vào: 28
- Mẫu xe cũ 4–9 chỗ được giữ: 25
- Quan sát bị loại: 3
- Nhóm tin riêng biệt: 25

## Lý do loại

Một quan sát có thể có nhiều lý do; tổng số lý do có thể lớn hơn số quan sát bị loại.

| Lý do | Số quan sát |
| --- | ---: |
| seats_out_of_scope | 2 |
| seats_unknown | 1 |

## Cờ cần rà soát trên mẫu được giữ

| Cờ | Số mẫu |
| --- | ---: |
| description_conflict_mileage | 2 |
| older_vehicle_low_mileage | 9 |

`older_vehicle_low_mileage`: tuổi xe >= 2 và kilomet < 1.000. Giữ nguyên giá trị nguồn, không tự nhân kilomet.

## Bổ sung từ mô tả

Chỉ bổ sung trường thiếu từ thông tin rõ nghĩa. Kilomet 0 của xe cũ có thể được bổ sung từ mô tả có đơn vị rõ ràng. Giá trị dương có sẵn được giữ khi mâu thuẫn.
Chi tiết từng phép bổ sung và mâu thuẫn: `description_audit.csv` (nếu phiên bản có).

| Trường | Số tin được bổ sung |
| --- | ---: |
| engine_capacity_l | 3 |
| mileage | 3 |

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
| body_type | 2 | 8.0% |
| origin | 0 | 0.0% |
| location | 0 | 0.0% |
| seller_type | 25 | 100.0% |
| posted_at | 0 | 0.0% |
| url | 0 | 0.0% |
| image | 0 | 0.0% |
| crawl_time | 0 | 0.0% |
| condition | 0 | 0.0% |
| seats | 0 | 0.0% |
| engine_capacity_l | 22 | 88.0% |
| trim | 10 | 40.0% |

## Độ phủ: source

| Giá trị | Số mẫu |
| --- | ---: |
| oto | 25 |

## Độ phủ: brand

| Giá trị | Số mẫu |
| --- | ---: |
| Ford | 2 |
| Honda | 5 |
| Hyundai | 3 |
| Kia | 2 |
| Land Rover | 1 |
| Lexus | 3 |
| Mazda | 1 |
| Mitsubishi | 1 |
| Porsche | 1 |
| Toyota | 6 |

## Độ phủ: model

| Giá trị | Số mẫu |
| --- | ---: |
| Attrage | 1 |
| BR-V | 1 |
| CR-V | 2 |
| Camry | 1 |
| City | 1 |
| Civic | 1 |
| Corolla Cross | 1 |
| Creta | 1 |
| Everest | 1 |
| Innova | 1 |
| LX 570 | 3 |
| Mazda 3 | 1 |
| Morning | 1 |
| Panamera | 1 |
| Raize | 1 |
| Range Rover Evoque | 1 |
| Ranger | 1 |
| Rush | 1 |
| Sedona | 1 |
| Stargazer | 2 |
| Vios | 1 |

## Độ phủ: year

| Giá trị | Số mẫu |
| --- | ---: |
| 2007 | 2 |
| 2008 | 1 |
| 2014 | 3 |
| 2015 | 1 |
| 2016 | 4 |
| 2017 | 1 |
| 2018 | 1 |
| 2019 | 1 |
| 2020 | 2 |
| 2021 | 1 |
| 2022 | 1 |
| 2023 | 1 |
| 2024 | 3 |
| 2025 | 3 |

## Độ phủ: location

| Giá trị | Số mẫu |
| --- | ---: |
| Bình Dương | 2 |
| Cầu Giấy - Hà Nội | 4 |
| Củ Chi - Tp.HCM | 1 |
| Hà Nội | 2 |
| Hưng Yên | 1 |
| Hải An - Hải Phòng | 1 |
| Kiên Giang | 1 |
| Thanh Xuân - Hà Nội | 1 |
| Thủ Đức - Tp.HCM | 1 |
| Thủy Nguyên - Hải Phòng | 1 |
| Tp.HCM | 6 |
| Vĩnh Phúc | 1 |
| Đoan Hùng - Phú Thọ | 2 |
| Đắk Lắk | 1 |

## Độ phủ: body_type

| Giá trị | Số mẫu |
| --- | ---: |
| bán tải | 1 |
| crossover | 1 |
| hatchback | 1 |
| mpv | 1 |
| sedan | 6 |
| suv | 10 |
| unknown | 2 |
| van/minivan | 3 |

## Độ phủ: seats

| Giá trị | Số mẫu |
| --- | ---: |
| 4 | 1 |
| 5 | 14 |
| 7 | 6 |
| 8 | 4 |

## Độ phủ: fuel

| Giá trị | Số mẫu |
| --- | ---: |
| diesel | 2 |
| gasoline | 22 |
| hybrid | 1 |

## Độ phủ: seller_type

| Giá trị | Số mẫu |
| --- | ---: |
| unknown | 25 |

## Giới hạn

- Dataset preparation only: no model has been trained or evaluated.
- Groups identify source/listing IDs; cross-listing vehicle matching is not implemented.
- Data-quality summaries are not evidence of model accuracy or market coverage.
- Electric engine capacity is not applicable, although its CSV cell is empty.
