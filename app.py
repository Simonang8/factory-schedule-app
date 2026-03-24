import streamlit as st
import pandas as pd
import datetime
import random

# --- 页面基本设置 ---
st.set_page_config(page_title="生产线排班系统 / System Penjadualan", layout="wide")

# --- 🌐 多语言词典 ---
TEXT = {
    "中文": {
        "title": "🏭 生产线排班系统 v9.1",
        "tab1": "📋 员工管理", "tab2": "⚙️ 机器管理", "tab3": "🏖️ 请假登记", "tab4": "📅 每日排班",
        "btn_save": "💾 保存修改", "btn_auto": "🚀 一键智能排班", 
        "btn_dl": "📥 下载 Excel (CSV)", "btn_html": "📄 下载精美报表 (HTML)",
        "msg_save": "✅ 成功保存！", "msg_sch": "✅ 排班生成成功！", "msg_err": "❌ 请至少开启一台机器并选择班次！",
        "vacant": "🈳 缺人", "none": "➖ 无需", "leave": "🤒 临时请假"
    },
    "English": {
        "title": "🏭 Production Scheduling System v9.1",
        "tab1": "📋 Staff Mgmt", "tab2": "⚙️ Machines", "tab3": "🏖️ Leave", "tab4": "📅 Schedule",
        "btn_save": "💾 Save Changes", "btn_auto": "🚀 Auto Generate Schedule", 
        "btn_dl": "📥 Download Excel (CSV)", "btn_html": "📄 Download Report (HTML)",
        "msg_save": "✅ Saved Successfully!", "msg_sch": "✅ Schedule Generated!", "msg_err": "❌ Please enable at least one machine and select a shift!",
        "vacant": "🈳 Vacant", "none": "➖ N/A", "leave": "🤒 On Leave"
    },
    "Bahasa Melayu": {
        "title": "🏭 Sistem Penjadualan Kilang v9.1",
        "tab1": "📋 Pekerja", "tab2": "⚙️ Mesin", "tab3": "🏖️ Cuti", "tab4": "📅 Jadual Harian",
        "btn_save": "💾 Simpan", "btn_auto": "🚀 Penjadualan Automatik", 
        "btn_dl": "📥 Muat Turun Excel (CSV)", "btn_html": "📄 Muat Turun Laporan (HTML)",
        "msg_save": "✅ Berjaya Disimpan!", "msg_sch": "✅ Jadual Berjaya Dijana!", "msg_err": "❌ Sila hidupkan sekurang-kurangnya satu mesin dan pilih syif!",
        "vacant": "🈳 Kosong", "none": "➖ T/B", "leave": "🤒 Cuti Sementara"
    }
}

lang_choice = st.sidebar.selectbox("🌐 语言 / Language / Bahasa", ["中文", "English", "Bahasa Melayu"])
t = TEXT[lang_choice] 

st.title(t["title"])

if 'staff_df' not in st.session_state:
    st.session_state.staff_df = pd.DataFrame([
        {"姓名": "张三", "职位": "Operator", "熟练机器": "M01, M02"},
        {"姓名": "Ali", "职位": "Packer", "熟练机器": "M01"},
        {"姓名": "Muthu", "职位": "Packer", "熟练机器": "M01, M02"},
    ])

if 'machines_df' not in st.session_state:
    st.session_state.machines_df = pd.DataFrame([
        {"是否开机": True, "机器编号": "M01", "生产产品": "Product A", "需要操作员": 1, "需要包装工": 2},
        {"是否开机": True, "机器编号": "M02", "生产产品": "Product B", "需要操作员": 1, "需要包装工": 1},
    ])

if 'schedule_df' not in st.session_state:
    st.session_state.schedule_df = pd.DataFrame()
if 'leave_records' not in st.session_state:
    st.session_state.leave_records = {}

tab1, tab2, tab3, tab4 = st.tabs([t["tab1"], t["tab2"], t["tab3"], t["tab4"]])

with tab1:
    edited_staff_df = st.data_editor(st.session_state.staff_df, num_rows="dynamic", use_container_width=True, column_config={"职位": st.column_config.SelectboxColumn("职位", options=["Operator", "Packer"])})
    if st.button(t["btn_save"], key="save_staff", type="primary"): st.session_state.staff_df = edited_staff_df; st.success(t["msg_save"])

with tab2:
    edited_machines_df = st.data_editor(st.session_state.machines_df, num_rows="dynamic", use_container_width=True)
    if st.button(t["btn_save"], key="save_mach", type="primary"): st.session_state.machines_df = edited_machines_df; st.success(t["msg_save"])

with tab3:
    leave_date_str = str(st.date_input("Date", datetime.date.today()))
    all_staff_names = st.session_state.staff_df["姓名"].dropna().tolist()
    current_leaves = st.session_state.leave_records.get(leave_date_str, [])
    selected_leaves = st.multiselect("Select Staff on Leave", all_staff_names, default=[n for n in current_leaves if n in all_staff_names])
    if st.button(t["btn_save"], key="save_leave", type="primary"): st.session_state.leave_records[leave_date_str] = selected_leaves; st.success(t["msg_save"])

with tab4:
    col3, col4 = st.columns(2)
    with col3: selected_date_str = str(st.date_input("Schedule Date", datetime.date.today()))
    with col4: selected_shifts = st.multiselect("Shifts", ["🌞 Morning (8-5)", "🌙 Night/OT (5+)"], default=["🌞 Morning (8-5)"])

    st.write("---")
    
    active_machines = [m for m in st.session_state.machines_df.to_dict('records') if m.get("是否开机", True) == True]
    parsed_staff = [{"姓名": s["姓名"], "职位": str(s.get("职位", "")), "熟练机器": [x.strip() for x in str(s.get("熟练机器", "")).replace("，", ",").split(",") if x.strip()]} for s in st.session_state.staff_df.to_dict('records') if s.get("姓名")]
    max_pk_needed = max([int(m.get("需要包装工", 1)) for m in active_machines] + [1]) if active_machines else 1

    if st.button(t["btn_auto"], type="primary"):
        if not selected_shifts or not active_machines:
            st.error(t["msg_err"])
        else:
            all_schedules = []
            people_on_leave = st.session_state.leave_records.get(selected_date_str, [])
            for current_shift in selected_shifts:
                available_staff = [s for s in parsed_staff if s["姓名"] not in people_on_leave]
                for m in active_machines:
                    m_id = str(m.get("机器编号", ""))
                    if not m_id: continue 
                    req_op, req_pk = int(m.get("需要操作员", 0)), int(m.get("需要包装工", 0))
                    
                    ops_pool = [s for s in available_staff if "Operator" in s["职位"]]
                    skilled_ops = [s for s in ops_pool if m_id in s["熟练机器"]]
                    chosen_op_name = t["vacant"]
                    if req_op > 0:
                        chosen_op = random.choice(skilled_ops) if skilled_ops else (random.choice(ops_pool) if ops_pool else None)
                        if chosen_op: chosen_op_name = chosen_op["姓名"]; available_staff.remove(chosen_op)
                    else: chosen_op_name = t["none"]

                    row_data = {"Date": selected_date_str, "Shift": current_shift, "Machine": m_id, "Product": m.get("生产产品", ""), "Operator": chosen_op_name}

                    pks_pool = [s for s in available_staff if "Packer" in s["职位"]]
                    for i in range(1, max_pk_needed + 1):
                        col_name = f"Packer {i}"
                        if i <= req_pk:
                            skilled_pks = [s for s in pks_pool if m_id in s["熟练机器"]]
                            chosen_pk = random.choice(skilled_pks) if skilled_pks else (random.choice(pks_pool) if pks_pool else None)
                            if chosen_pk: row_data[col_name] = chosen_pk["姓名"]; pks_pool.remove(chosen_pk); available_staff.remove(chosen_pk)
                            else: row_data[col_name] = t["vacant"]
                        else: row_data[col_name] = t["none"]
                    all_schedules.append(row_data)

            st.session_state.schedule_df = pd.DataFrame(all_schedules)
            st.success(t["msg_sch"])

    if not st.session_state.schedule_df.empty:
        all_options = [s["姓名"] for s in parsed_staff] + [t["vacant"], t["none"], t["leave"]]
        col_configs = {"Operator": st.column_config.SelectboxColumn("Operator", options=all_options)}
        for i in range(1, max_pk_needed + 1): col_configs[f"Packer {i}"] = st.column_config.SelectboxColumn(f"Packer {i}", options=all_options)
        st.session_state.schedule_df = st.data_editor(st.session_state.schedule_df, column_config=col_configs, use_container_width=True, hide_index=True)
        
        # --- 下载按钮区域 ---
        st.write("---")
        col_dl1, col_dl2 = st.columns(2)
        
        with col_dl1:
            # 下载 CSV
            csv_data = st.session_state.schedule_df.to_csv(index=False).encode('utf-8-sig')
            st.download_button(label=t["btn_dl"], data=csv_data, file_name=f"Schedule_{selected_date_str}.csv", mime="text/csv", use_container_width=True)
            
        with col_dl2:
            # 下载带格式的 HTML 报表
            html_table = st.session_state.schedule_df.to_html(index=False, justify='center')
            html_content = f"""
            <html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                body {{ font-family: sans-serif; padding: 20px; }}
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #dddddd; text-align: center; padding: 8px; }}
                th {{ background-color: #f2f2f2; }}
            </style></head>
            <body><h2>🏭 {t['title']} - {selected_date_str}</h2>{html_table}</body></html>
            """
            st.download_button(label=t["btn_html"], data=html_content, file_name=f"Schedule_{selected_date_str}.html", mime="text/html", use_container_width=True)