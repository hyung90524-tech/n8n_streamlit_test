import streamlit as st
import requests
import uuid
import time

# 페이지 설정
st.set_page_config(
    page_title="N8N 챗봇",
    page_icon="💬",
    layout="wide"
)

# 기본 웹훅 URL (n8n.ipynb에서 가져온 값 - /webhook/로 수정)
DEFAULT_WEBHOOK_URL = "https://sihyunglee.app.n8n.cloud/webhook/efbc3da3-a41b-4102-b794-4d96b7ad2e4b"

# 세션 초기화
if "messages" not in st.session_state:
    st.session_state.messages = []
    
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "webhook_url" not in st.session_state:
    st.session_state.webhook_url = DEFAULT_WEBHOOK_URL

def get_n8n_response(user_input: str, session_id: str, webhook_url: str) -> tuple[str, bool]:
    """N8N 웹훅으로 메시지를 전송하고 응답을 받아옵니다.
    
    Returns:
        tuple: (응답 메시지, 성공 여부)
    """
    try:
        params = {
            "chatInput": user_input,
            "sessionId": session_id
        }
        
        response = requests.get(webhook_url, params=params, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        output = result.get("output", "응답을 받을 수 없습니다.")
        
        if not output or output.strip() == "":
            return "응답이 비어있습니다.", False
            
        return output, True
        
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            return "❌ 웹훅 URL을 찾을 수 없습니다. URL을 확인해주세요.", False
        elif e.response.status_code == 500:
            return "❌ 서버 오류가 발생했습니다. 잠시 후 다시 시도해주세요.", False
        else:
            return f"❌ HTTP 오류 ({e.response.status_code}): {str(e)}", False
            
    except requests.exceptions.Timeout:
        return "❌ 요청 시간이 초과되었습니다. 네트워크를 확인하거나 잠시 후 다시 시도해주세요.", False
        
    except requests.exceptions.ConnectionError:
        return "❌ 연결에 실패했습니다. 인터넷 연결을 확인해주세요.", False
        
    except requests.exceptions.RequestException as e:
        return f"❌ 네트워크 오류: {str(e)}", False
        
    except ValueError as e:
        return f"❌ 응답 파싱 오류: JSON 형식이 올바르지 않습니다. ({str(e)})", False
        
    except Exception as e:
        return f"❌ 예상치 못한 오류가 발생했습니다: {str(e)}", False

# 제목
st.title("💬 N8N 챗봇")
st.caption(f"세션 ID: {st.session_state.session_id[:8]}...")

# 채팅 히스토리 표시
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 사용자 입력 받기
if prompt := st.chat_input("메시지를 입력하세요..."):
    # 사용자 메시지를 채팅 히스토리에 추가
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # 사용자 메시지 표시
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # 챗봇 응답 생성
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        
        # 응답 받기
        with st.spinner("응답을 기다리는 중..."):
            response, success = get_n8n_response(prompt, st.session_state.session_id, st.session_state.webhook_url)
        
        if success:
            # 스트리밍 형식으로 답변 표시 (글자 단위로 빠르게)
            def stream_response(text: str):
                """텍스트를 스트리밍 형식으로 출력하는 제너레이터 (글자 단위)"""
                accumulated = ""
                for char in text:
                    accumulated += char
                    yield accumulated
                    # 글자 단위로 매우 짧은 지연 (빠른 스트리밍 효과)
                    # 0.005초로 설정하여 빠른 타이핑 효과
                    time.sleep(0.005)
            
            # 스트리밍 표시 (글자 단위로 점진적 표시)
            full_response = ""
            for chunk in stream_response(response):
                full_response = chunk
                message_placeholder.markdown(chunk + "▌")
            
            # 마지막 커서 제거
            message_placeholder.markdown(full_response)
            
            # 챗봇 응답을 채팅 히스토리에 추가
            st.session_state.messages.append({"role": "assistant", "content": full_response})
        else:
            message_placeholder.error(response)

# 사이드바에 정보 표시
with st.sidebar:
    st.header("⚙️ 설정")
    
    # 웹훅 URL 설정
    st.subheader("웹훅 URL")
    webhook_url_input = st.text_input(
        "N8N 웹훅 URL",
        value=st.session_state.webhook_url,
        help="N8N 웹훅 URL을 입력하세요",
        key="webhook_url_input",
        label_visibility="visible"
    )
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("💾 URL 저장", use_container_width=True):
            if webhook_url_input.strip():
                st.session_state.webhook_url = webhook_url_input.strip()
                st.success("✅ URL이 저장되었습니다!")
                st.rerun()
            else:
                st.error("URL을 입력해주세요.")
    
    with col2:
        if st.button("🔄 기본값 복원", use_container_width=True):
            st.session_state.webhook_url = DEFAULT_WEBHOOK_URL
            st.rerun()
    
    # 연결 테스트
    if st.button("🔍 연결 테스트", use_container_width=True):
        test_url = webhook_url_input.strip() if webhook_url_input.strip() else st.session_state.webhook_url
        if test_url:
            with st.spinner("연결 테스트 중..."):
                test_response, success = get_n8n_response("테스트", "test", test_url)
                if success:
                    st.success("✅ 연결 성공!")
                else:
                    st.error(test_response)
        else:
            st.warning("URL을 먼저 입력해주세요.")
    
    st.markdown("---")
    
    st.header("ℹ️ 정보")
    st.markdown("""
    **N8N 챗봇**에 오신 것을 환영합니다!
    
    ### 사용 방법
    1. 사이드바에서 웹훅 URL을 확인하세요
    2. 하단 입력창에 질문을 입력하세요
    3. Enter 키를 눌러 전송하세요
    4. 챗봇의 응답을 확인하세요
    
    ### 세션 관리
    - 각 대화는 고유한 세션 ID로 관리됩니다
    - 새로고침하면 세션이 초기화됩니다
    """)
    
    if st.button("🗑️ 대화 기록 지우기"):
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()
    
    st.markdown("---")
    st.markdown(f"**총 메시지 수**: {len(st.session_state.messages)}")
    st.markdown(f"**세션 ID**: `{st.session_state.session_id}`")
    
    # URL 상태 표시
    st.markdown("---")
    st.markdown("### 🔗 연결 상태")
    if st.session_state.webhook_url:
        st.code(st.session_state.webhook_url[:50] + "...", language=None)

