import streamlit as st
from knowledge_base import KnowledgeBase
import fpg_rpg, forward_chaining

USER = "admin"
PASSWORD = "123"

# ==============================
#  LOGIN
# ==============================
def login():
    st.sidebar.subheader("Đăng nhập quản trị")

    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False

    if st.session_state["logged_in"]:
        st.sidebar.success("Đã đăng nhập (Admin)")
        if st.sidebar.button("Đăng xuất"):
            st.session_state["logged_in"] = False
            st.rerun()
        return

    # Form đăng nhập
    user = st.sidebar.text_input("Username")
    pwd = st.sidebar.text_input("Password", type="password")

    if st.sidebar.button("Đăng nhập"):
        # chỉnh user/pass tùy bạn
        if user == USER and pwd == PASSWORD:
            st.session_state["logged_in"] = True
            st.sidebar.success("Đăng nhập thành công!")
            st.rerun()
        else:
            st.sidebar.error("Sai username hoặc password!")


# ==============================
#  INIT KB
# ==============================
def init_kb():
    if "kb" not in st.session_state:
        st.session_state["kb"] = KnowledgeBase()
    return st.session_state["kb"]


# ==============================
#  PAGE 1 – QUẢN LÝ KB
# ==============================
def page_manage_kb(kb: KnowledgeBase):
    st.header("1. Quản lý Luật và Sự kiện")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Danh sách luật")
        if kb.rules:
            for rid, (left, right) in sorted(kb.rules.items()):
                st.write(f"r{rid}: {' ∧ '.join(left)} → {right}")
        else:
            st.info("Chưa có luật nào.")

    with col2:
        st.subheader("Các sự kiện (GT)")
        if kb.facts:
            st.write(", ".join(sorted(kb.facts)))
        else:
            st.info("Chưa có sự kiện nào.")

    st.markdown("---")

    # ====================================
    # CHỈ HIỂN THỊ FORM SỬA/XÓA KHI ĐĂNG NHẬP
    # ====================================
    if not st.session_state["logged_in"]:
        st.warning("⚠ Bạn cần đăng nhập để thêm/sửa/xóa luật và sự kiện.")
        return

    # ====================================
    # FORM THÊM LUẬT
    # ====================================
    st.subheader("Thêm luật mới")
    with st.form("add_rule_form", clear_on_submit=True):
        left_str = st.text_input("Tiền đề (phân tách bằng dấu phẩy)", placeholder="ví dụ: ho,sốt,đau_họng")
        right_str = st.text_input("Hậu đề (ví dụ: cúm)")
        submit_add = st.form_submit_button("Thêm luật")

        if submit_add:
            left = [s.strip() for s in left_str.split(",") if s.strip()]
            try:
                rid = kb.add_rule(left, right_str)
                for fact in left:
                    kb.add_fact(fact)
                st.session_state["kb"] = kb
                st.success(f"Đã thêm luật r{rid} và cập nhật GT")
                st.rerun()
            except Exception as e:
                st.error(str(e))

    st.markdown("---")

    # ====================================
    # SỬA / XÓA LUẬT
    # ====================================
    st.subheader("Sửa hoặc Xóa luật")
    if kb.rules:
        rule_id = st.number_input("Chọn rID để sửa hoặc xóa",
                                  min_value=1,
                                  max_value=max(kb.rules.keys()),
                                  step=1)
        if rule_id in kb.rules:
            left_old, right_old = kb.rules[rule_id]
            left_new = st.text_input("Tiền đề mới", value=",".join(left_old), key=f"edit_left_{rule_id}")
            right_new = st.text_input("Hậu đề mới", value=right_old, key=f"edit_right_{rule_id}")

            col_upd, col_del = st.columns(2)
            with col_upd:
                if st.button("Cập nhật luật", key=f"update_{rule_id}"):
                    kb.update_rule(
                        rule_id,
                        [s.strip() for s in left_new.split(",") if s.strip()],
                        right_new
                    )
                    kb.facts = set(f for _, (l, _) in kb.rules.items() for f in l)
                    st.session_state["kb"] = kb
                    st.success(f"Đã cập nhật luật r{rule_id} và đồng bộ GT")
                    st.rerun()

            with col_del:
                if st.button("Xóa luật", key=f"delete_{rule_id}"):
                    kb.delete_rule(rule_id)
                    kb.facts = set(f for _, (l, _) in kb.rules.items() for f in l)
                    st.session_state["kb"] = kb
                    st.warning(f"Đã xóa luật r{rule_id} và cập nhật GT")
                    st.rerun()
    else:
        st.info("Chưa có luật để sửa hoặc xóa.")

    st.markdown("---")

    # ====================================
    # LƯU / TẢI KB
    # ====================================
    st.subheader("Lưu / Tải cơ sở tri thức")
    col_exp, col_imp = st.columns(2)
    with col_exp:
        if st.button("Xuất KB (JSON)"):
            st.code(kb.to_json(), language="json")

    with col_imp:
        uploaded = st.file_uploader("Tải KB từ file JSON", type=["json"])
        if uploaded and "kb_loaded" not in st.session_state:
            import json
            data = json.loads(uploaded.read().decode("utf-8"))
            kb.load_json(json.dumps(data))
            kb.facts = set(f for _, (l, _) in kb.rules.items() for f in l)
            st.session_state["kb"] = kb
            st.session_state["kb_loaded"] = True
            st.success("Đã tải KB và cập nhật GT")
            st.rerun()


# ==============================
#  PAGE 2 – VẼ FPG
# ==============================
def page_draw_fpg(kb):
    st.header("2. Vẽ đồ thị FPG")

    if not kb.rules:
        st.warning("Chưa có luật nào trong cơ sở tri thức.")
        return

    if st.button("Vẽ đồ thị FPG"):
        G = fpg_rpg.build_fpg(kb.rules)
        html = fpg_rpg.draw_graph(G, highlight_nodes=kb.facts, title="Đồ thị FPG")
        st.components.v1.html(html, height=700, scrolling=True)


# ==============================
#  PAGE 3 – SUY DIỄN
# ==============================
def page_forward_chaining_fpg(kb):
    st.header("3. Suy diễn tiến (theo FPG)")

    if not kb.rules:
        st.warning("Chưa có luật nào trong cơ sở tri thức.")
        return

    if not kb.facts:
        st.warning("Chưa có sự kiện (GT).")
        return

    selected_facts = st.multiselect(
        "Chọn các sự kiện làm giả thiết (triệu chứng):",
        options=sorted(kb.facts),
        placeholder="Chọn triệu chứng..."
    )

    if not selected_facts:
        st.info("Vui lòng chọn ít nhất một giả thiết để bắt đầu suy diễn.")
        return

    st.write(f"Giả thiết ban đầu: **{', '.join(selected_facts)}**")

    if st.button("Chạy suy diễn theo FPG"):
        inferred, trace, possible_diseases, used_rules = forward_chaining.forward_chaining_graph(
            kb.rules, set(selected_facts)
        )

        # ==== CHỈ HIỂN THỊ KẾT LUẬN CUỐI ====
        st.markdown("---")
        if possible_diseases:
            st.success("Các bệnh có thể chẩn đoán: " + ", ".join(possible_diseases))
        else:
            st.warning("Không thể chẩn đoán được bệnh nào từ các giả thiết hiện tại.")

        # ==== THÊM NÚT MỞ/ẨN VẾT SUY DIỄN ====
        with st.expander("Hiển thị vết suy diễn"):
            st.subheader("Vết suy diễn")
            for step in trace:
                st.write("- " + step)

            rul = " → ".join(f"r{i}" for i in used_rules)
            st.write("Vết luật: " + rul)


# ==============================
#  MAIN
# ==============================
def main():
    st.set_page_config(page_title="Hệ cơ sở tri thức (FPG)", layout="wide")
    st.title("HỆ CƠ SỞ TRI THỨC - SUY DIỄN TIẾN THEO FPG")

    login()  # gọi login sidebar

    kb = init_kb()

    st.sidebar.title("Chức năng")
    page = st.sidebar.radio(
        "Chọn chức năng:",
        [
            "1 Quản lý Luật & Sự kiện",
            "2 Vẽ đồ thị FPG",
            "3 Suy diễn TIẾN (FPG)"
        ],
    )

    if page.startswith("1"):
        page_manage_kb(kb)
    elif page.startswith("2"):
        page_draw_fpg(kb)
    elif page.startswith("3"):
        page_forward_chaining_fpg(kb)


if __name__ == "__main__":
    main()
