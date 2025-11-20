from typing import Dict, List, Tuple, Set
from collections import deque


def forward_chaining_graph(
    rules: Dict[int, Tuple[List[str], str]],
    facts: Set[str]
):
    trace = []
    known_facts = set(facts)
    used_rules = set()

    trace.append("Bắt đầu suy diễn tiến với THOA là hàng đợi (Queue)")

    # Hàm LOC: tìm các luật thỏa mãn vế trái ⊆ known_facts
    def LOC():
        return [rid for rid, (left, _) in rules.items()
                if rid not in used_rules and all(p in known_facts for p in left)]

    # Khởi tạo THOA
    THOA = deque(LOC())

    while THOA:
        rid = THOA.popleft()
        left, right = rules[rid]

        # Nếu luật không còn hợp lệ thì bỏ qua
        if rid in used_rules:
            continue
        if not all(p in known_facts for p in left):
            continue

        # Áp dụng luật
        used_rules.add(rid)
        known_facts.add(right)

        trace.append(f"Áp dụng r{rid}: {' ∧ '.join(left)} → {right}")

        # Cập nhật lại THOA sau mỗi lần áp dụng
        THOA = deque(LOC())

    # Tìm các bệnh có thể chẩn đoán
    all_rights = {r for _, (_, r) in rules.items()}
    all_lefts = {p for _, (l, _) in rules.items() for p in l}
    possible_diseases = sorted((all_rights - all_lefts) & known_facts)

    trace.append("Suy diễn hoàn tất.")
    if possible_diseases:
        trace.append("Các bệnh có thể chẩn đoán: " + ", ".join(possible_diseases))
    else:
        trace.append("Không thể chẩn đoán được bệnh nào từ các giả thiết hiện tại.")

    return known_facts, trace, possible_diseases, used_rules
