# -*- coding: utf-8 -*-
import math
import urllib.parse

import folium
import pandas as pd
import streamlit as st
from geopy.geocoders import Nominatim
from haversine import haversine
from streamlit_folium import st_folium
from streamlit_geolocation import streamlit_geolocation

# Korean labels
COL_NAME = "\uc8fc\ucc28\uc7a5\uba85"
COL_BASE_TIME = "\uc8fc\ucc28\uae30\ubcf8\uc2dc\uac04"
COL_BASE_FEE = "\uc8fc\ucc28\uae30\ubcf8\uc694\uae08"
COL_UNIT_TIME = "\ucd94\uac00\ub2e8\uc704\uc2dc\uac04"
COL_UNIT_FEE = "\ucd94\uac00\ub2e8\uc704\uc694\uae08"
COL_DAILY_MAX = "1\uc77c\uc8fc\ucc28\uad8c\uc694\uae08"
COL_LAT = "\uc704\ub3c4"
COL_LON = "\uacbd\ub3c4"

# [수정됨] 파일 이름을 아주 단순하고 에러 없는 영어로 변경!
MAIN_FILE = "main.csv"
EV_FILE = "ev.csv"

st.set_page_config(page_title="주차장 찾기 도우미", layout="wide")

@st.cache_data
def load_data():
    def read_csv_final(path):
        for enc in ["cp949", "utf-8-sig", "euc-kr", "utf-8"]:
            try:
                return pd.read_csv(path, encoding=enc)
            except Exception:
                continue
        try:
            return pd.read_csv(path, encoding="utf-8", encoding_errors="replace")
        except Exception:
            return None

    df = read_csv_final(MAIN_FILE)
    ev_df = read_csv_final(EV_FILE)
    if df is None:
        st.error("Parking CSV file was not found.")
        return pd.DataFrame()

    for col in [COL_BASE_TIME, COL_BASE_FEE, COL_UNIT_TIME, COL_UNIT_FEE, COL_DAILY_MAX, COL_LAT, COL_LON]:
        if col not in df.columns:
            df[col] = 0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    if COL_NAME not in df.columns:
        df[COL_NAME] = "Unknown"

    if ev_df is not None and COL_NAME in ev_df.columns:
        ev_list = set(ev_df[COL_NAME].dropna().unique())
        df["has_ev"] = df[COL_NAME].apply(lambda x: x in ev_list)
    else:
        df["has_ev"] = False

    return df[(df[COL_LAT] != 0) & (df[COL_LON] != 0)].copy()

def calculate_fee(row, parking_time_min):
    base_t = row[COL_BASE_TIME]
    base_f = row[COL_BASE_FEE]
    unit_t = row[COL_UNIT_TIME]
    unit_f = row[COL_UNIT_FEE]
    daily_max = row[COL_DAILY_MAX]
    if parking_time_min <= base_t:
        fee = base_f
    else:
        fee = base_f + math.ceil((parking_time_min - base_t) / (unit_t if unit_t > 0 else 5)) * unit_f
    return min(fee, daily_max) if daily_max > 0 else fee

def get_naver_url(end_name, end_lon, end_lat, start_pos=None, start_name="출발지"):
    def to_mercator(lon, lat):
        x = lon * 20037508.34 / 180
        y = math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * 6378137.0
        return x, y
        
    ex, ey = to_mercator(end_lon, end_lat)
    enc_end = urllib.parse.quote(end_name)
    
    if start_pos:
        sx, sy = to_mercator(start_pos[1], start_pos[0])
        enc_start = urllib.parse.quote(start_name)
        return f"https://map.naver.com/p/directions/{sx},{sy},{enc_start}/{ex},{ey},{enc_end}/-/car"
    else:
        return f"https://map.naver.com/p/directions/-/{ex},{ey},{enc_end}/-/car"

# 세션 상태(저장소) 초기화
if "results" not in st.session_state:
    st.session_state.results = None
if "target_pos" not in st.session_state:
    st.session_state.target_pos = None
if "searched" not in st.session_state:
    st.session_state.searched = False

st.markdown(
    """
    <style>
    .main .block-container {padding-top: 1.2rem; padding-bottom: 1.2rem;}
    .hero {
        background: linear-gradient(135deg, #4f46e5 0%, #0ea5e9 100%);
        border-radius: 16px;
        padding: 20px 24px;
        color: white;
        margin-bottom: 8px;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.18);
    }
    .hero h1 {margin: 0; font-size: 1.9rem; font-weight: 700;}
    .hero p {margin: 6px 0 0 0; opacity: .95;}
    .rank-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 12px 14px;
        margin-bottom: 10px;
    }
    .rank-title {font-size: 1rem; font-weight: 700; margin-bottom: 4px;}
    .rank-meta {color: #334155; font-size: .93rem;}
    .naver-btn {
        display: inline-block;
        margin-top: 6px;
        padding: 4px 10px;
        background-color: #03c75a;
        color: white !important;
        text-decoration: none;
        border-radius: 6px;
        font-weight: bold;
        font-size: 0.85rem;
    }
    .naver-btn:hover { background-color: #02b350; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
        <h1>🚗 주차장 찾기 도우미</h1>
        <p>주차 요금, 거리, EV 충전 여부를 한 번에 비교해 추천해요.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.caption("※ 안내: 제공되는 차량 및 도보 소요 시간은 거리 기반의 예상치입니다. 실시간 교통상황이나 세부 도로 환경에 따라 실제와 다를 수 있으니 참고용으로만 활용해 주세요.")

with st.sidebar:
    st.header("📍 검색 설정")
    use_current_loc = st.toggle("🌍 내 현재 위치 사용하기", value=False)
    
    geo_location = None
    if use_current_loc:
        geo_location = streamlit_geolocation()
        st.caption("💡 현재 위치를 불러오는 중입니다...")
        
    st.divider()
    st.write("🔍 **목적지 설정**")
    address_input = st.text_input(
        "목적지 주소", 
        value="강남구 테헤란로 152", 
        disabled=use_current_loc
    )
    
    parking_time = st.slider("주차 희망 시간(분)", 30, 720, 180, step=30)
    ev_only = st.toggle("⚡ 전기차 충전소 있는 곳만 보기")
    search_btn = st.button("주차장 검색 시작", type="primary", use_container_width=True)

df = load_data()

if search_btn and not df.empty:
    st.session_state.searched = True
    st.session_state.target_pos = None  
    
    if use_current_loc and geo_location and geo_location.get('latitude'):
        st.session_state.target_pos = (geo_location['latitude'], geo_location['longitude'])
        st.success("현재 위치를 기반으로 주차장을 검색합니다!")
    else:
        if use_current_loc:
            st.warning("현재 위치를 불러오지 못해 입력된 주소로 대체 검색합니다.")
        
        try:
            geolocator = Nominatim(user_agent="gangnam_parking_helper_final")
            location = geolocator.geocode(address_input, timeout=10)
        except Exception as e:
            st.error("주소 검색 엔진과의 통신이 원활하지 않습니다. 잠시 후 다시 시도해 주세요.")
            location = None
            
        if not location:
            if not use_current_loc:
                st.error("주소를 찾을 수 없습니다. 주소를 정확히 입력해 주세요.")
            st.session_state.results = "empty"
        else:
            st.session_state.target_pos = (location.latitude, location.longitude)
            
    if st.session_state.target_pos:
        temp_df = df.copy()
        temp_df["distance"] = temp_df.apply(
            lambda x: haversine(st.session_state.target_pos, (x[COL_LAT], x[COL_LON])),
            axis=1,
        )
        
        nearby = temp_df[temp_df["distance"] <= 1.0].copy()
        if ev_only:
            nearby = nearby[nearby["has_ev"] == True]
            
        if nearby.empty:
            st.session_state.results = "empty"
        else:
            nearby["total_fee"] = nearby.apply(lambda x: calculate_fee(x, parking_time), axis=1)
            nearby["walk_time"] = nearby["distance"].apply(lambda x: math.ceil(x * 21))
            nearby["drive_time"] = nearby["distance"].apply(lambda x: math.ceil(x * 3.5) + 1)
            
            st.session_state.results = (
                nearby.sort_values(by=["total_fee", "walk_time", "distance"])
                .reset_index(drop=True)
                .head(3)
            )

if st.session_state.searched:
    if isinstance(st.session_state.results, str) and st.session_state.results == "empty":
        st.warning("조건에 맞는 주차장이 주변(1km 이내)에 없습니다.")
    elif st.session_state.results is not None:
        
        results = st.session_state.results
        m1, m2, m3 = st.columns(3)
        with m1:
            st.metric("추천 개수", f"{len(results)}개")
        with m2:
            st.metric("최저 예상 요금", f"{int(results['total_fee'].min()):,}원")
        with m3:
            st.metric("가장 가까운 거리", f"{results['distance'].min():.2f} km")

        col1, col2 = st.columns([1, 1.2])
        with col1:
            for i, row in results.iterrows():
                ev_text = "⚡" if row["has_ev"] else ""
                
                start_label = "내 현재 위치" if use_current_loc else address_input
                naver_url = get_naver_url(row[COL_NAME], row[COL_LON], row[COL_LAT], st.session_state.target_pos, start_name=start_label)

                st.markdown(
                    (
                        '<div class="rank-card">'
                        f'<div class="rank-title">{i + 1}위. {row[COL_NAME]} {ev_text}</div>'
                        f'<div class="rank-meta">요금 <b>{int(row["total_fee"]):,}원</b> | '
                        f'차로 약 <b>{int(row["drive_time"])}분</b> | '
                        f'도보 예상 <b>{int(row["walk_time"])}분</b> | '
                        f'직선거리 <b>{row["distance"]:.2f} km</b></div>'
                        f'<a href="{naver_url}" target="_blank" class="naver-btn">🧭 네이버 길찾기 연동</a>'
                        "</div>"
                    ),
                    unsafe_allow_html=True,
                )
        with col2:
            m = folium.Map(
                location=st.session_state.target_pos,
                zoom_start=15,
                tiles="CartoDB positron",
                control_scale=True,
            )
            folium.Marker(
                st.session_state.target_pos,
                popup="<b>📍 출발지</b>",
                tooltip="출발지",
                icon=folium.Icon(color="red", icon="star"),
            ).add_to(m)
            folium.CircleMarker(
                location=st.session_state.target_pos,
                radius=14,
                color="#ef4444",
                weight=2,
                fill=True,
                fill_color="#fca5a5",
                fill_opacity=0.35,
            ).add_to(m)
            
            for _, row in results.iterrows():
                start_label = "내 현재 위치" if use_current_loc else address_input
                naver_url = get_naver_url(row[COL_NAME], row[COL_LON], row[COL_LAT], st.session_state.target_pos, start_name=start_label)
                
                folium.Marker(
                    [row[COL_LAT], row[COL_LON]],
                    tooltip=row[COL_NAME],
                    popup=(
                        f"<div style='min-width:180px'>"
                        f"<b>{row[COL_NAME]}</b><br>"
                        f"요금: {int(row['total_fee']):,}원<br>"
                        f"차로: 약 {int(row['drive_time'])}분<br>"
                        f"예상 도보: 약 {int(row['walk_time'])}분<br>"
                        f"EV: {'가능' if row['has_ev'] else '없음'}<br>"
                        f"<a href='{naver_url}' target='_blank' style='display:inline-block; margin-top:8px; padding:4px 8px; background:#03c75a; color:white; border-radius:4px; text-decoration:none;'>네이버 길찾기 연동</a>"
                        f"</div>"
                    ),
                    icon=folium.Icon(
                        color="orange" if row["has_ev"] else "blue",
                        icon="bolt" if row["has_ev"] else "info-sign",
                    ),
                ).add_to(m)
            st_folium(m, width=650, height=460, key="parking_map")