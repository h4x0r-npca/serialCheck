# SerialCheck

> 시리얼 포트 프린터 검색기 / Serial Port Printer Finder

---

## 한국어

### 소개
상점에서 시리얼 포트(COM 포트)로 연결된 **ESC/POS 영수증 프린터**의 포트 번호와 통신 속도를 자동으로 찾아주는 도구입니다.  
배달의민족, 요기요, 쿠팡이츠 등 배달 플랫폼 프로그램에 프린터를 등록할 때 필요한 설정값을 빠르게 확인할 수 있습니다.

### 주요 기능
- **포트 목록 탭** — 현재 PC에 연결된 모든 COM 포트와 장치 이름 표시
- **포트 스캔 / 통신 테스트 탭** — 선택한 포트(또는 전체)에 대해 주요 통신 속도(9600 ~ 115200 bps)로 자동 스캔
- **ESC/POS 비트 패턴 검증** — 잘못된 속도에서 우연히 응답이 오는 오탐지를 필터링
- **인쇄 테스트** — 결과 목록에서 항목 선택 후 실제 텍스트를 출력해 눈으로 속도 정확성 확인
- **결과 안내 메시지** — 프린터 감지 시 포트·속도 정보와 함께 프로그램 설정 안내 팝업 표시
- **Windows 7 호환** — Python 3.8 32-bit 기반 빌드

### 결과 색상 의미
| 색상 | 의미 |
|------|------|
| 🟢 초록 | 프린터 감지됨 (자동 검증 통과) |
| 🟡 노랑 | 응답은 있지만 속도 불일치 가능 → 인쇄 테스트 권장 |
| 흰색 | 응답 없음 |

### 사용 방법
1. `dist/SerialCheck.exe` 실행
2. **포트 목록** 탭에서 연결된 포트 확인
3. **포트 스캔** 탭에서 `스캔 시작` 클릭
4. 초록색 행이 감지되면 팝업 안내에 따라 설정
5. 불확실한 경우 해당 행 선택 → `인쇄 테스트` 클릭 → 영수증 확인

### 빌드 방법 (소스에서 EXE 생성)
**요구 사항:** Python 3.8 32-bit (`py -3.8-32`)

```bash
# 의존성 및 PyInstaller 설치 후 EXE 빌드
build.bat
```

또는 직접 실행:
```bash
py -3.8-32 -m pip install pyserial==3.5
py -3.8-32 -m pip install pyinstaller==4.10
py -3.8-32 -m PyInstaller --onefile --windowed --name SerialCheck main.py
```

### 개발 환경
| 항목 | 버전 |
|------|------|
| Python | 3.8.x (32-bit) |
| pyserial | 3.5 |
| PyInstaller | 4.10 |
| 지원 OS | Windows 7 / 8 / 10 / 11 |

### 만든이
- **kyo** — dersertfox@kakao.com
- 블로그: [https://blog.naver.com/kyodrummer](https://blog.naver.com/kyodrummer)

---

## English

### Overview
A lightweight GUI tool to **automatically find the COM port number and baud rate** of an ESC/POS receipt printer connected via serial port.  
Designed for shop technicians who need to quickly identify printer settings for delivery platform apps (e.g., Baemin, Yogiyo, Coupang Eats).

### Features
- **Port List tab** — Lists all available COM ports with device descriptions
- **Scan / Communication Test tab** — Scans selected port(s) across common baud rates (9600 ~ 115200 bps)
- **ESC/POS bit-pattern validation** — Filters false positives caused by noise responses at incorrect baud rates
- **Print Test** — Sends actual text to the printer so the user can visually confirm the correct baud rate
- **Result popup** — Shows port and baud rate info with setup instructions when a printer is detected
- **Windows 7 compatible** — Built with Python 3.8 32-bit

### Result Row Colors
| Color | Meaning |
|-------|---------|
| 🟢 Green | Printer detected (passed bit-pattern validation) |
| 🟡 Yellow | Response received but baud rate may be wrong → use Print Test |
| White | No response |

### How to Use
1. Run `dist/SerialCheck.exe`
2. Check connected ports in the **Port List** tab
3. Click `Start Scan` in the **Scan** tab
4. Follow the popup instructions when a green row appears
5. If uncertain, select a row → click `Print Test` → verify the printout

### Build from Source
**Requirement:** Python 3.8 32-bit (`py -3.8-32`)

```bash
# Install dependencies and build EXE
build.bat
```

Or manually:
```bash
py -3.8-32 -m pip install pyserial==3.5
py -3.8-32 -m pip install pyinstaller==4.10
py -3.8-32 -m PyInstaller --onefile --windowed --name SerialCheck main.py
```

### Environment
| Item | Version |
|------|---------|
| Python | 3.8.x (32-bit) |
| pyserial | 3.5 |
| PyInstaller | 4.10 |
| Supported OS | Windows 7 / 8 / 10 / 11 |

### Author
- **kyo** — dersertfox@kakao.com
- Blog: [https://blog.naver.com/kyodrummer](https://blog.naver.com/kyodrummer)

---

## License

MIT License — free to use, modify, and distribute.
