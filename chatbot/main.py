import streamlit as st
import streamlit.components.v1 as components
import json
import os

st.set_page_config(layout="wide") # 화면 넓게 쓰기
st.title("🍓 3D AI Strawberry Farm Simulation")

# --- 1. 데이터 및 상태 관리 ---
# 7일치 가상 데이터 (선도농가 vs 시험농가 데이터 기반)
farm_data = [
    {"day": 1, "temp": 17.0, "hum": 82, "status": "Optimal"},
    {"day": 2, "temp": 16.5, "hum": 83, "status": "Optimal"},
    {"day": 3, "temp": 15.0, "hum": 75, "status": "Warning: Low Temp"}, # 생산량 저하 경고
    {"day": 4, "temp": 13.3, "hum": 77, "status": "CRITICAL: Low Temp"}, # 생산량 4kg/3.3m2
    {"day": 5, "temp": 18.0, "hum": 90, "status": "CRITICAL: High Hum"}, # 곰팡이 위험
    {"day": 6, "temp": 17.5, "hum": 80, "status": "Recovering"},
    {"day": 7, "temp": 20.0, "hum": 55, "status": "Harvest Ready"} # 11월 중순 수확기
]

# 사이드바에서 날짜 선택
selected_day = st.sidebar.slider("Simulation Day", 1, 7, 1)
current_data = farm_data[selected_day - 1]

# 데이터를 Three.js로 넘기기 위해 JSON으로 변환
data_json = json.dumps(current_data)

# --- 2. Three.js 시각화 (HTML/JS) ---
# 지우 님의 strawberry.glb 파일 경로 (예: Streamlit 앱 파일과 같은 폴더)
glb_url = "http://localhost:8501/static/strawberry.glb" # 테스트용 모델
# 지우 님은 나중에 로컬 파일 경로 또는 실제 GitHub URL로 변경하세요.
# 예: glb_url = "https://your-github-raw-url/strawberry.glb"

three_js_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>360 Strawberry Viewer</title>
    <style>
        body {{ margin: 0; padding: 0; overflow: hidden; background-color: #f0f2f6; }}
        #container {{ width: 100%; height: 600px; }}
    </style>
</head>
<body>
    <div id="container"></div>

    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdn.jsdelivr.net/gh/mrdoob/three.js@r128/examples/js/loaders/GLTFLoader.js"></script>
    <script src="https://cdn.jsdelivr.net/gh/mrdoob/three.js@r128/examples/js/controls/OrbitControls.js"></script>

    <script>
        const farmData = {data_json}; // 파이썬 데이터를 자바스크립트로 가져오기

        // --- Basic Setup ---
        const scene = new THREE.Scene();
        scene.background = new THREE.Color( 0xcccccc ); // 배경색

        const camera = new THREE.PerspectiveCamera(75, window.innerWidth / 600, 0.1, 1000);
        camera.position.set(0, 1, 3); // 카메라 초기 위치

        const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true }});
        renderer.setSize(window.innerWidth, 600);
        renderer.outputEncoding = THREE.sRGBEncoding; // GLTF 색상 정확하게
        document.getElementById('container').appendChild(renderer.domElement);

        // --- Lights ---
        const ambientLight = new THREE.AmbientLight(0xffffff, 0.5);
        scene.add(ambientLight);
        const directionalLight = new THREE.DirectionalLight(0xffffff, 1);
        directionalLight.position.set(5, 5, 5);
        scene.add(directionalLight);

        // --- OrbitControls (365도 회전 및 줌) ---
        const controls = new THREE.OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true; // 부드러운 회전 효과
        controls.dampingFactor = 0.05;
        controls.enableZoom = true; // 줌 활성화 (마우스 휠)
        controls.minDistance = 1; // 줌인 한계
        controls.maxDistance = 10; // 줌아웃 한계

        // --- ★ GLTF Loader (Sphere 대신 GLB 로드 ★) ---
        const loader = new THREE.GLTFLoader();
        let strawberry;

        loader.load(
            '{glb_url}', // 지우 님의 GLB 파일 URL
            function (gltf) {{
                strawberry = gltf.scene;
                
                // --- 데이터에 따른 시각화 변화 로직 ---
                if (farmData.status.includes('High Hum')) {{
                    // 곰팡이 상황: 재질 색상을 회색으로 변경
                    strawberry.traverse( function ( child ) {{
                        if ( child.isMesh ) {{
                            child.material.color.set(0x777777);
                        }}
                    }} );
                }} else if (farmData.status.includes('Low Temp')) {{
                    // 냉해 상황: 크기를 줄임
                    strawberry.scale.set(0.5, 0.5, 0.5);
                }} else {{
                    // 정상/수확기: 크기 1, 빨간색
                    strawberry.scale.set(1, 1, 1);
                }}

                scene.add(strawberry);
                console.log('Model loaded!');
            }},
            function (xhr) {{
                console.log((xhr.loaded / xhr.total * 100) + '% loaded');
            }},
            function (error) {{
                console.error('An error happened', error);
            }}
        );

        // --- Animation Loop ---
        function animate() {{
            requestAnimationFrame(animate);
            controls.update(); // OrbitControls 업데이트 필수!
            renderer.render(scene, camera);
        }}
        animate();

        // --- Resize Event ---
        window.addEventListener('resize', onWindowResize, false);
        function onWindowResize() {{
            camera.aspect = window.innerWidth / 600;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, 600);
        }}

    </script>
</body>
</html>
"""

components.html(three_js_html, height=620, scrolling=True)

# --- 3. AI TTS 및 분석 결과 출력 섹션 ---
st.header(f"Day {selected_day} AI Assistant Report")
st.write(f"Temp: {current_data['temp']}°C | Hum: {current_data['hum']}%")

if st.button("Ask AI Expert"):
    # OpenAI API 연동 코드 넣기
    st.info("Analyzing data based on Pioneer vs Trial farm metrics...")
    # 예시 결과 (실제로는 OpenAI TTS 오디오 링크와 함께 텍스트 출력)
    if current_data['status'] == 'CRITICAL: Low Temp':
        st.warning("경고: 선도농가보다 온도가 현저히 낮습니다. 생산량이 4kg로 급감할 수 있으니 즉시 보광등을 켜고 온도를 높이세요!")