"""Review all exact-key model candidates against the archived crawl descriptions.

Evidence flags are heuristics, not confirmation that two listings are one vehicle.
This script never updates the input dataset or previous review files.
"""
from collections import Counter
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path
import hashlib
import json
import re
import unicodedata

import pandas as pd
from car_data.modeling import candidate_groups, load_data


DATASET = 'used-cars-v1-cefc90b244c173b6'
OUT = Path('data/analysis') / DATASET / 'modeling'
RAW = Path('data/datasets') / DATASET / 'inputs/raw/all_sources.csv'


def norm(value):
    text = unicodedata.normalize('NFKC', str(value or '')).casefold()
    return ' '.join(re.findall(r'[^\W_]+', text, flags=re.UNICODE))


def description(value):
    try:
        obj = json.loads(value)
    except (ValueError, TypeError):
        return ''
    return str(obj.get('description') or '') if isinstance(obj, dict) else ''


def number(value):
    try:
        f = float(value)
        return f if pd.notna(f) else None
    except (TypeError, ValueError):
        return None


def origin_category(value):
    value = norm(value)
    if value in {'domestic', 'việt nam', 'trong nước'}:
        return 'domestic'
    if value in {'imported', 'nước khác', 'thái lan', 'nhật bản', 'hàn quốc', 'đức', 'mỹ', 'đài loan', 'trung quốc'}:
        return 'imported'
    return ''


def main():
    data, manifest = load_data('data', DATASET)
    with RAW.open('rb') as handle:
        raw_sha = hashlib.file_digest(handle, 'sha256').hexdigest()
    expected_raw = next(x['sha256'] for x in manifest['inputs'] if x['path'] == 'raw/all_sources.csv')
    if raw_sha != expected_raw:
        raise ValueError('Archived raw input does not match its dataset manifest')
    groups, indices = candidate_groups(data)
    rows = data.loc[indices].copy()
    rows['candidate_group'] = groups.loc[indices]
    raw = pd.read_csv(RAW, low_memory=False, dtype={'listing_id': str}, keep_default_na=False)
    # source_row is the 1-based physical CSV line including its header.
    raw_rows = []
    for _, row in rows.iterrows():
        assert row.source_file == 'raw/all_sources.csv'
        ix = int(row.source_row) - 2
        assert 0 <= ix < len(raw)
        record = raw.iloc[ix]
        assert str(record.source) == str(row.source)
        assert str(record.listing_id) == str(row.listing_id)
        raw_rows.append(record)
    rows['description'] = [description(r.raw_json) for r in raw_rows]
    rows['description_length'] = rows.description.map(lambda v: len(norm(v)))
    rows['listing'] = rows.source.astype(str) + ':' + rows.listing_id.astype(str)
    rows['previous_sample'] = rows.candidate_group.isin(set(pd.read_csv(OUT / 'candidate_review_groups_checked.csv').candidate_group))
    prev = pd.read_csv(OUT / 'candidate_review_pairs_checked.csv').fillna('')
    prev_pairs = {(r.candidate_group, frozenset((str(r.listing_a), str(r.listing_b)))): r.evidence for _, r in prev.iterrows()}

    cols = ['candidate_group','observation_id','listing','title','url','brand','model','year',
            'price','mileage_for_analysis','fuel','transmission','body_type','origin','condition','engine_capacity_l', 'location',
            'trim','description_length','source_file','source_row','previous_sample']
    rows.sort_values(['candidate_group','listing'])[cols].to_csv(OUT / 'candidate_review_all_records.csv', index=False, encoding='utf-8-sig')
    records = []
    for group, frame in rows.groupby('candidate_group', sort=True):
        for (_, a), (_, b) in combinations(frame.iterrows(), 2):
            da, db = norm(a.description), norm(b.description)
            # Token matching makes punctuation and case irrelevant. autojunk=False avoids
            # discarding common words; largest shared passage is shown as a word count.
            wa, wb = da.split(), db.split()
            blocks = SequenceMatcher(None, wa, wb, autojunk=False).get_matching_blocks() if wa and wb else []
            longest = max((block.size for block in blocks), default=0)
            ratio = round(SequenceMatcher(None, wa, wb, autojunk=False).ratio(), 3) if wa and wb else 0.0
            if min(len(wa),len(wb)) >= 20 and (longest >= 20 or ratio >= .85):
                status = 'mo_ta_tuong_dong_cao_can_xac_minh'
            elif longest >= 10 or (min(len(wa),len(wb)) >= 20 and ratio >= .55):
                status = 'mo_ta_co_doan_tuong_dong_can_xem'
            else:
                status = 'chua_du_bang_chung_tu_mo_ta'
            flags = []
            for field in ['transmission', 'body_type', 'condition']:
                va, vb = a[field], b[field]
                if pd.notna(va) and pd.notna(vb) and norm(va) not in {'', 'missing'} and norm(vb) not in {'', 'missing'} and norm(va) != norm(vb):
                    flags.append('khac_' + field)
            oa, ob = origin_category(a.origin), origin_category(b.origin)
            if oa and ob and oa != ob:
                flags.append('khac_nhom_xuat_xu')
            ea, eb = number(a.engine_capacity_l), number(b.engine_capacity_l)
            if ea is not None and eb is not None and abs(ea-eb) > .1:
                flags.append('khac_dung_tich_dong_co')
            if any(re.search(r'\b(thu mua|mua xe|cần mua)\b', norm(s)) for s in (a.title,b.title)):
                flags.append('tieu_de_co_the_la_tin_mua')
            pa, pb = number(a.price), number(b.price)
            delta = abs(pa-pb)/max(pa,pb) if pa and pb else None
            if delta is not None and delta > .2:
                flags.append('chenh_gia_tren_20_phan_tram')
            prior = prev_pairs.get((group, frozenset((a.listing,b.listing))), '')
            records.append({'candidate_group':group, 'listing_a':a.listing, 'url_a':a.url,
                            'title_a':a.title,'price_a':a.price,'listing_b':b.listing,'url_b':b.url,
                            'title_b':b.title,'price_b':b.price,'description_words_a':len(wa),
                            'description_words_b':len(wb),'longest_common_words':longest,
                            'description_similarity':ratio,'automatic_evidence':status,
                            'cautions':'; '.join(flags),'previous_review_evidence':prior,
                            'note':'Cùng nhóm chỉ là nghi vấn; mô tả có thể sao chép. Chưa xác nhận cùng xe.'})
    pairs = pd.DataFrame(records)
    pairs.to_csv(OUT / 'candidate_review_all_pairs.csv',index=False,encoding='utf-8-sig')
    group_rows=[]
    for group, frame in rows.groupby('candidate_group', sort=True):
        p=pairs[pairs.candidate_group==group]
        group_rows.append({'candidate_group':group,'listings':len(frame),'pairs':len(p),
                           'high_similarity_pairs':int((p.automatic_evidence=='mo_ta_tuong_dong_cao_can_xac_minh').sum()),
                           'some_similarity_pairs':int((p.automatic_evidence=='mo_ta_co_doan_tuong_dong_can_xem').sum()),
                           'insufficient_text_evidence_pairs':int((p.automatic_evidence=='chua_du_bang_chung_tu_mo_ta').sum()),
                           'pairs_with_cautions':int(p.cautions.astype(bool).sum()),
                           'previously_reviewed_pairs':int(p.previous_review_evidence.astype(bool).sum()),
                           'in_previous_sample':bool(frame.previous_sample.iloc[0])})
    pd.DataFrame(group_rows).to_csv(OUT / 'candidate_review_all_groups.csv',index=False,encoding='utf-8-sig')
    previous_found = sum(bool(p['previous_review_evidence']) for p in records)
    assert previous_found == len(prev_pairs), (previous_found, len(prev_pairs))
    stats={'dataset_id':DATASET,'observations_sha256':manifest['artifacts']['observations.csv'],
           'raw_sha256':raw_sha,
           'model_eligible_rows':len(data),'candidate_groups':len(group_rows),'candidate_rows':len(rows),
           'candidate_pairs':len(pairs),'pair_classification':dict(Counter(pairs.automatic_evidence)),
           'pairs_with_cautions':int(pairs.cautions.astype(bool).sum()),
           'rows_without_description':int((rows.description_length==0).sum()),
           'previous_sample_groups':int(rows.loc[rows.previous_sample,'candidate_group'].nunique()),
           'previous_pairs_found':previous_found}
    (OUT / 'candidate_review_all_summary.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(stats,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
