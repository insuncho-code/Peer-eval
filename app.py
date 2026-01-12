import streamlit as st
import pandas as pd

# --- 1. 초기 데이터 설정 (샘플 50명 명단 생성) ---
# 실제 운영 시에는 아래 리스트를 교수님의 학생 명단으로 수정만 하시면 됩니다.
if 'db' not in st.session_state:
    students = []
    for team_num in range(1, 11):  # 10개 팀 가정
        for i in range(1, 6):      # 팀당 5명
            students.append({
                '학번': f"2024{team_num:02d}{i:02d}",
                '이름': f"학생{team_num}_{i}",
                '팀': f"Team {team_num}",
                '비밀번호': None,
                '득표수': 0,
                '투표완료': False
            })
    st.session_state.db = pd.DataFrame(students)

st.set_page_config(page_title="재료종합설계 동료평가", layout="centered")
st.title("🏗️ 재료종합설계 동료평가 시스템")
st.info("기여도가 높은 팀원 2명에게 투표해주세요. (본인 제외)")

# --- 2. 로그인 화면 ---
menu = ["로그인 및 투표", "관리자 결과 확인"]
choice = st.sidebar.selectbox("메뉴", menu)

if choice == "로그인 및 투표":
    with st.form("login_form"):
        input_id = st.text_input("학번 입력")
        input_name = st.text_input("이름 입력")
        input_pw = st.text_input("비밀번호 4자리 설정/입력", type="password")
        submit_login = st.form_submit_button("접속하기")

    if submit_login:
        db = st.session_state.db
        user_match = db[(db['학번'] == input_id) & (db['이름'] == input_name)]
        
        if not user_match.empty:
            idx = user_match.index[0]
            # 비밀번호 초기 설정 및 검증
            if db.loc[idx, '비밀번호'] is None:
                st.session_state.db.loc[idx, '비밀번호'] = input_pw
                st.session_state.current_user = idx
                st.success("비밀번호가 등록되었습니다.")
            elif db.loc[idx, '비밀번호'] == input_pw:
                st.session_state.current_user = idx
            else:
                st.error("비밀번호가 일치하지 않습니다.")
        else:
            st.error("명단에 없는 정보입니다. 학번과 이름을 확인해주세요.")

    # --- 3. 투표 화면 ---
    if 'current_user' in st.session_state:
        idx = st.session_state.current_user
        user_info = st.session_state.db.loc[idx]
        
        if user_info['투표완료']:
            st.warning(f"✅ {user_info['이름']}님은 이미 투표를 완료하셨습니다.")
        else:
            st.subheader(f"[{user_info['팀']}] 팀원 투표")
            # 본인 제외 같은 팀원 찾기
            teammates = st.session_state.db[
                (st.session_state.db['팀'] == user_info['팀']) & 
                (st.session_state.db['학번'] != user_info['학번'])
            ]
            
            selected = []
            for _, row in teammates.iterrows():
                if st.checkbox(f"{row['이름']} ({row['학번']})", key=row['학번']):
                    selected.append(row['학번'])
            
            if st.button("투표 제출하기"):
                if len(selected) == 2:
                    for s_id in selected:
                        st.session_state.db.loc[st.session_state.db['학번'] == s_id, '득표수'] += 1
                    st.session_state.db.loc[idx, '투표완료'] = True
                    st.success("투표가 완료되었습니다! 창을 닫으셔도 됩니다.")
                    st.rerun()
                else:
                    st.error("반드시 2명을 선택해야 합니다.")

# --- 4. 관리자 화면 (결과 집계 및 엑셀 다운로드) ---
elif choice == "관리자 결과 확인":
    st.subheader("📊 팀별 최종 평가 결과")
    
    # 비밀번호 보호 (교수님 전용)
    admin_pw = st.text_input("관리자 비밀번호를 입력하세요", type="password")
    if admin_pw == "admin1234": # 실제 사용 시 변경 권장
        final_df = st.session_state.db.copy()
        
        # 점수 계산 로직
        def calculate_score(group):
            # 득표수 순으로 내림차순 정렬
            group = group.sort_values(by='득표수', ascending=False)
            unique_votes = sorted(group['득표수'].unique(), reverse=True)
            
            def assign_points(vote):
                if vote == unique_votes[0]: return 100 # 1등
                elif len(unique_votes) > 1 and vote == unique_votes[1]: return 95 # 2등
                else: return 90 # 그 외
            
            group['최종점수'] = group['득표수'].apply(assign_points)
            return group

        result_df = final_df.groupby('팀').apply(calculate_score).reset_index(drop=True)
        st.dataframe(result_df[['팀', '이름', '학번', '득표수', '최종점수']])
        
        # 엑셀 다운로드 버튼
        csv = result_df.to_csv(index=False).encode('utf-8-sig')
        st.download_button("결과 파일(CSV) 다운로드", csv, "final_eval_results.csv", "text/csv")
