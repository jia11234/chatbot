import streamlit as st
import streamlit.components.v1 as components
import base64
import os
from openai import OpenAI
from dotenv import load_dotenv
from gtts import gTTS
import speech_recognition as sr

load_dotenv()
client = OpenAI()

st.set_page_config(layout="wide", page_title="AI Strawberry Farm")
st.title("🍓 실시간 딸기 농장")


# 오디오 파일 인코딩해서 자동 플레이 되게 함
def autoplay_audio(file_path):
    with open(file_path, "rb") as f:
        data = f.read()
        b64 = base64.b64encode(data).decode()
        md = f"""
            <audio autoplay="true">
            <source src="data:audio/mp3;base64,{b64}" type="audio/mp3">
            </audio>
            """
        st.markdown(md, unsafe_allow_html=True)

# 음성 텍스트로 변환
def get_voice_input():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        st.toast("🎤 목소리를 듣고 있습니다.")
        try:
            audio = recognizer.listen(source, phrase_time_limit=10)
            text = recognizer.recognize_google(audio, language='ko-KR')
            return text
        except Exception as e:
            st.warning("음성을 인식하지 못했습니다.")

# 딸기 스마트팜 데이터
# 아침은 과습과 온도가 낮기 때문에 상태가 나쁨임
scenario_data = [
    {"time": "6:00", "co2": 841, "cum_solar": 0, "dew_point": 7, "hum": 94, "solar": 0, "temp": 8, "soil_ec": 1, "soil_ph": 4, "soil_temp": 11, "out_hum": 0, "status": "나쁨"},   
    {"time": "7:00", "co2": 829, "cum_solar": 0, "dew_point": 7, "hum": 94, "solar": 1, "temp": 8, "soil_ec": 1, "soil_ph": 4, "soil_temp": 11, "out_hum": 0, "status": "나쁨"},
    {"time": "8:00", "co2": 785, "cum_solar": 16, "dew_point": 8, "hum": 93, "solar": 49, "temp": 9, "soil_ec": 1, "soil_ph": 4, "soil_temp": 11, "out_hum": 0, "status": "보통"},  
    {"time": "9:00", "co2": 585, "cum_solar": 66, "dew_point": 10, "hum": 87, "solar": 132, "temp": 13, "soil_ec": 1, "soil_ph": 4, "soil_temp": 11, "out_hum": 1, "status": "보통"},
    {"time": "10:00", "co2": 387, "cum_solar": 126, "dew_point": 15, "hum": 84, "solar": 171, "temp": 18, "soil_ec": 1, "soil_ph": 4, "soil_temp": 11, "out_hum": 2, "status": "보통"},
    {"time": "11:00", "co2": 319, "cum_solar": 200, "dew_point": 16, "hum": 73, "solar": 212, "temp": 21, "soil_ec": 1, "soil_ph": 4, "soil_temp": 11, "out_hum": 5, "status": "보통"},
    {"time": "12:00", "co2": 341, "cum_solar": 277, "dew_point": 14, "hum": 66, "solar": 201, "temp": 21, "soil_ec": 1, "soil_ph": 4, "soil_temp": 11, "out_hum": 6, "status": "보통"},
    {"time": "13:00", "co2": 331, "cum_solar": 323, "dew_point": 15, "hum": 71, "solar": 132, "temp": 20, "soil_ec": 1, "soil_ph": 4, "soil_temp": 12, "out_hum": 5, "status": "보통"}
]

# 세션 초기화 기본값 13:00
if "data_idx" not in st.session_state: st.session_state.data_idx = 7
if "messages" not in st.session_state: st.session_state.messages = []
if "voice_prompt" not in st.session_state: st.session_state.voice_prompt = None

# 현재 데이터 계산
curr = scenario_data[st.session_state.data_idx]
# --- 화면 구성 ---

col_left, col_right = st.columns([1, 1])

# 모니터링 및 3D 모델 렌더링
with col_left:
    st.subheader(f"실시간 모니터링")
    
    # 3D 모델 (googleapis사용)
    if os.path.exists("glb/strawberry.glb") and curr['time'] != '6:00' and curr['time'] != '7:00':
        with open("glb/strawberry.glb", "rb") as f:
            glb_base64 = base64.b64encode(f.read()).decode()
        html_code = f"""
            <script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/3.3.0/model-viewer.min.js"></script>
            <model-viewer src="data:model/gltf-binary;base64,{glb_base64}" auto-rotate camera-controls 
                style="width: 100%; height: 400px; background-color: #f0f2f6; border-radius: 15px;">
            </model-viewer>
        """
        components.html(html_code, height=420)
    else:
        with open("glb/strawberry2.glb", "rb") as f:
            glb_base64 = base64.b64encode(f.read()).decode()
        html_code = f"""
            <script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/3.3.0/model-viewer.min.js"></script>
            <model-viewer src="data:model/gltf-binary;base64,{glb_base64}" auto-rotate camera-controls 
                style="width: 100%; height: 400px; background-color: #f0f2f6; border-radius: 15px;">
            </model-viewer>
        """
        components.html(html_code, height=420)
    
    # 스마트팜 상태 표시
    st.write("시간", f"{curr['time']}")
    m_col1, m_col2, m_col3 = st.columns(3)
    m_col1.metric("내부 온도", f"{curr['temp']}℃")
    m_col2.metric("내부 습도", f"{curr['hum']}%")
    m_col3.metric("내부 CO2", f"{curr['co2']} ppm")
    
    m_col4, m_col5, m_col6 = st.columns(3)
    m_col4.metric("지중 온도", f"{curr['soil_temp']}℃")
    m_col5.metric("토양 EC", f"{curr['soil_ec']} dS/m")
    m_col6.metric("토양 PH", f"{curr['soil_ph']} ph")
    
    m_col7, m_col8, m_col9 = st.columns(3)
    m_col7.metric("내부 일사", f"{curr['solar']} W/m²")
    m_col8.metric("누적 일사", f"{curr['cum_solar']} J/cm²")
    m_col9.metric("외부 습도", f"{curr['out_hum']}%")
    
    if st.button("이전 시간"):
        st.session_state.data_idx = (st.session_state.data_idx -1) % len(scenario_data)
        st.rerun()  

# AI 챗봇
with col_right:
    st.subheader("💬 AI 농부한테 다 물어보세요")

    chat_container = st.container(height=450)
    with chat_container:
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.write(message["content"])

    # 음성 인식 버튼
    if st.button("🎤 목소리로 질문하기"):
        recognized_text = get_voice_input()
        if recognized_text:
            st.session_state.voice_prompt = recognized_text

    # 입력 처리 (음성 또는 텍스트)
    text_input = st.chat_input("딸기 상태에 대해 물어보세요!")
    prompt = st.session_state.voice_prompt if st.session_state.voice_prompt else text_input
    
    if prompt:
        # 사용자 메세지 기록
        st.session_state.messages.append({"role": "user", "content": prompt})
        with chat_container:
            with st.chat_message("user"):
                st.write(prompt)
        
        # 답변 생성
        with chat_container:
            with st.chat_message("assistant"):
                # 현재 농장 상태 넘겨줌
                farm_status = (f"시간:{curr['time']}, 온도:{curr['temp']}도, 습도:{curr['hum']}%, "
                           f"CO2:{curr['co2']}ppm, 지중온도:{curr['soil_temp']}도, "
                           f"토양EC:{curr['soil_ec']}, 토양PH:{curr['soil_ph']}, "
                           f"일사량:{curr['solar']}W, 누적일사:{curr['cum_solar']}J")
                system_instruction = {
                    "role": "system", 
                    "content": f'''너는 스마트팜 전문가 및 20년 차 베테랑 딸기 농부입니다. 
                                사용자는 이제 막 스마트팜으로 딸기를 기르고 있는 초보 농부입니다. 
                                아무것도 모르는 상태이므로 현재 농장 상태를 기반으로 딸기의 상태를 예측하고 
                                정말 도움 되는 조언과 정확한 답변을 해야 합니다. 왜냐하면 딸기의 상태가 바로 돈과 직결되기 때문입니다.
                                그리고 이 사용자는 자신의 퇴직금으로 어렵게 차린 거이기 때문에 무조건 좋은 결과를 내야 합니다.
                                마지막으로 초보 농부에게 말로 답변하듯이 답변은 두 문장 정도로 최대한 요약해서 답변해 주세요.
                                 \n{farm_status}'''
                }
                api_messages = [system_instruction] + st.session_state.messages

                response = client.chat.completions.create(
                    model="gpt-4o-mini", 
                    messages=api_messages
                )
                ans = response.choices[0].message.content
                st.write(ans)
                st.session_state.messages.append({"role": "assistant", "content": ans})

                # TTS
                speech_file = "response.mp3"
                tts = gTTS(text=ans, lang="ko")
                tts.save(speech_file)
                autoplay_audio(speech_file)
        
        # 음성 초기화
        st.session_state.voice_prompt = None