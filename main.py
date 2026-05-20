import tkinter as tk
from tkinter import ttk, messagebox
import threading
import webbrowser
import serial
import serial.tools.list_ports

VERSION   = "1.0"
BAUDRATES = [9600, 19200, 38400, 57600, 115200]

# ESC/POS DLE EOT 1 응답 비트 마스크
# 규격상 bit 0,1,3,5,6,7 은 반드시 0 이어야 함 (0xEB)
_DLEOT_VALID_MASK = 0xEB


class SerialCheckerApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"시리얼 포트 프린터 검색기  v{VERSION}")
        self.root.geometry("700x540")
        self.root.resizable(True, True)
        self._scanning = False
        self._build_ui()
        self._build_footer()
        self._refresh_ports()

    def _build_ui(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        tab1 = ttk.Frame(self.notebook)
        self.notebook.add(tab1, text="  포트 목록  ")
        self._build_tab1(tab1)

        tab2 = ttk.Frame(self.notebook)
        self.notebook.add(tab2, text="  포트 스캔 / 통신 테스트  ")
        self._build_tab2(tab2)

    # ------------------------------------------------------------------
    # Footer
    # ------------------------------------------------------------------
    def _build_footer(self):
        footer = ttk.Frame(self.root)
        footer.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=(0, 6))

        ttk.Label(footer, text=f"만든이 : kyo (dersertfox@kakao.com)   v{VERSION}",
                  foreground="gray", font=("맑은 고딕", 8)).pack(side=tk.LEFT)

        link = tk.Label(footer, text="https://blog.naver.com/kyodrummer",
                        foreground="#0066cc", cursor="hand2",
                        font=("맑은 고딕", 8, "underline"))
        link.pack(side=tk.LEFT, padx=(8, 0))
        link.bind("<Button-1>", lambda e: webbrowser.open("https://blog.naver.com/kyodrummer"))

    # ------------------------------------------------------------------
    # Tab 1: Port List
    # ------------------------------------------------------------------
    def _build_tab1(self, parent):
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill=tk.X, padx=8, pady=(8, 4))
        ttk.Button(btn_frame, text="새로고침", command=self._refresh_ports).pack(side=tk.LEFT)
        ttk.Label(btn_frame, text="   더블클릭하면 스캔 탭에 포트가 자동으로 입력됩니다.").pack(side=tk.LEFT)

        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

        cols = ("port", "desc", "hwid")
        self.port_tree = ttk.Treeview(frame, columns=cols, show="headings")
        self.port_tree.heading("port", text="포트")
        self.port_tree.heading("desc", text="장치 설명")
        self.port_tree.heading("hwid", text="VID:PID")
        self.port_tree.column("port", width=80, anchor=tk.CENTER)
        self.port_tree.column("desc", width=400)
        self.port_tree.column("hwid", width=170)

        sb = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.port_tree.yview)
        self.port_tree.configure(yscrollcommand=sb.set)
        self.port_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.LEFT, fill=tk.Y)

        self.port_tree.bind("<Double-1>", self._on_port_doubleclick)

    # ------------------------------------------------------------------
    # Tab 2: Scan & Test
    # ------------------------------------------------------------------
    def _build_tab2(self, parent):
        ctrl = ttk.LabelFrame(parent, text="스캔 설정")
        ctrl.pack(fill=tk.X, padx=8, pady=8)

        ttk.Label(ctrl, text="포트:").grid(row=0, column=0, padx=6, pady=6, sticky=tk.W)
        self.port_var = tk.StringVar(value="전체 스캔")
        self.port_combo = ttk.Combobox(ctrl, textvariable=self.port_var, width=14, state="readonly")
        self.port_combo.grid(row=0, column=1, padx=4, pady=6)

        ttk.Label(ctrl, text="통신 속도:").grid(row=0, column=2, padx=6, sticky=tk.W)
        self.baud_var = tk.StringVar(value="전체")
        self.baud_combo = ttk.Combobox(ctrl, textvariable=self.baud_var, width=14, state="readonly")
        self.baud_combo["values"] = ["전체"] + [str(b) for b in BAUDRATES]
        self.baud_combo.current(0)
        self.baud_combo.grid(row=0, column=3, padx=4, pady=6)

        self.scan_btn = ttk.Button(ctrl, text="스캔 시작", command=self._start_scan)
        self.scan_btn.grid(row=0, column=4, padx=(10, 4), pady=6)

        # 인쇄 테스트 버튼 (결과 행 선택 시 활성화)
        self.print_btn = ttk.Button(ctrl, text="인쇄 테스트",
                                    command=self._do_print_test, state=tk.DISABLED)
        self.print_btn.grid(row=0, column=5, padx=(0, 6), pady=6)

        ttk.Label(ctrl, text="← 결과 선택 후 클릭 (실제 출력으로 속도 확인)",
                  foreground="gray", font=("맑은 고딕", 8)).grid(
            row=1, column=0, columnspan=6, padx=6, pady=(0, 6), sticky=tk.W)

        # Summary label
        self.summary_var = tk.StringVar(value="")
        ttk.Label(
            parent,
            textvariable=self.summary_var,
            foreground="darkgreen",
            font=("맑은 고딕", 10, "bold"),
            wraplength=660,
            justify=tk.LEFT,
        ).pack(fill=tk.X, padx=8, pady=(0, 2))

        self.progress = ttk.Progressbar(parent, mode="determinate")
        self.progress.pack(fill=tk.X, padx=8, pady=(0, 4))

        frame2 = ttk.Frame(parent)
        frame2.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

        cols = ("port", "baud", "result", "raw")
        self.result_tree = ttk.Treeview(frame2, columns=cols, show="headings")
        self.result_tree.heading("port", text="포트")
        self.result_tree.heading("baud", text="통신 속도")
        self.result_tree.heading("result", text="결과")
        self.result_tree.heading("raw", text="응답 / 상태")
        self.result_tree.column("port", width=80, anchor=tk.CENTER)
        self.result_tree.column("baud", width=100, anchor=tk.CENTER)
        self.result_tree.column("result", width=220)
        self.result_tree.column("raw", width=240)
        self.result_tree.tag_configure("found",  background="#c8f0c8")
        self.result_tree.tag_configure("mismatch", background="#fff0c0")

        sb2 = ttk.Scrollbar(frame2, orient=tk.VERTICAL, command=self.result_tree.yview)
        self.result_tree.configure(yscrollcommand=sb2.set)
        self.result_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb2.pack(side=tk.LEFT, fill=tk.Y)

        # 행 선택 시 인쇄 테스트 버튼 활성화
        self.result_tree.bind("<<TreeviewSelect>>", self._on_result_select)

    # ------------------------------------------------------------------
    # Port refresh
    # ------------------------------------------------------------------
    def _refresh_ports(self):
        ports = sorted(serial.tools.list_ports.comports(), key=lambda x: x.device)
        for row in self.port_tree.get_children():
            self.port_tree.delete(row)
        for p in ports:
            hwid = p.hwid if p.hwid and p.hwid != "n/a" else ""
            self.port_tree.insert("", tk.END, values=(p.device, p.description, hwid))

        port_list = ["전체 스캔"] + [p.device for p in ports]
        self.port_combo["values"] = port_list
        if self.port_var.get() not in port_list:
            self.port_var.set("전체 스캔")

    def _on_port_doubleclick(self, event):
        sel = self.port_tree.selection()
        if not sel:
            return
        port = self.port_tree.item(sel[0])["values"][0]
        if port in list(self.port_combo["values"]):
            self.port_var.set(port)
        self.notebook.select(1)

    def _on_result_select(self, event):
        """결과 행 선택 시 인쇄 테스트 버튼 활성화."""
        sel = self.result_tree.selection()
        self.print_btn.config(state=tk.NORMAL if sel else tk.DISABLED)

    # ------------------------------------------------------------------
    # Scan logic
    # ------------------------------------------------------------------
    def _start_scan(self):
        if self._scanning:
            return
        self._scanning = True
        self.scan_btn.config(state=tk.DISABLED)
        self.print_btn.config(state=tk.DISABLED)
        self.summary_var.set("스캔 중...")
        for row in self.result_tree.get_children():
            self.result_tree.delete(row)
        self.progress["value"] = 0

        port_sel = self.port_var.get()
        baud_sel = self.baud_var.get()
        ports = (
            [p.device for p in serial.tools.list_ports.comports()]
            if port_sel == "전체 스캔"
            else [port_sel]
        )
        bauds = BAUDRATES if baud_sel == "전체" else [int(baud_sel)]

        if not ports:
            self.summary_var.set("연결된 COM 포트가 없습니다. 프린터 연결 상태를 확인하세요.")
            self._scanning = False
            self.scan_btn.config(state=tk.NORMAL)
            return

        total = len(ports) * len(bauds)
        threading.Thread(
            target=self._scan_worker, args=(ports, bauds, total), daemon=True
        ).start()

    def _run_with_timeout(self, port, baud, timeout=3):
        """serial.Serial() 열기 자체가 블로킹될 수 있으므로 전체 시간 제한을 적용한다."""
        result_box = ["시간 초과", ""]
        def run():
            result_box[0], result_box[1] = self._test_port(port, baud)
        t = threading.Thread(target=run, daemon=True)
        t.start()
        t.join(timeout)
        return result_box[0], result_box[1]

    def _scan_worker(self, ports, bauds, total):
        found_list = []
        done = 0
        for port in ports:
            for baud in bauds:
                result, raw = self._run_with_timeout(port, baud, timeout=3)
                done += 1
                tag = "found" if result == "프린터 감지됨 ✓" else (
                      "mismatch" if result == "응답 있음 (속도 불일치)" else "")
                row = (port, f"{baud} bps", result, raw)
                if result == "프린터 감지됨 ✓":
                    found_list.append((port, baud))
                pct = int(done / total * 100)
                self.root.after(0, self._update_result, row, tag, pct)
        self.root.after(0, self._scan_done, found_list)

    def _test_port(self, port, baud):
        """
        ESC/POS DLE EOT 1 명령으로 프린터 감지.
        응답 바이트의 비트 패턴을 검증해 잘못된 속도의 오응답을 걸러낸다.

        ESC/POS 규격 DLE EOT 1 응답 비트:
          bit 7,6,5,3,1,0 → 항상 0 (마스크 0xEB)
          bit 4           → 0=온라인, 1=오프라인
          bit 2           → drawer kick 핀 상태
        """
        try:
            ser = serial.Serial(port, baud, timeout=1, write_timeout=1)
            ser.flushInput()
            ser.write(b'\x10\x04\x01')  # DLE EOT 1
            data = ser.read(4)
            ser.close()

            if data:
                byte = data[0]
                if byte & _DLEOT_VALID_MASK == 0:
                    # 비트 패턴 유효 → 올바른 속도
                    status = "오프라인" if (byte & 0x10) else "온라인"
                    return "프린터 감지됨 ✓", f"상태:{status}  (0x{byte:02X})"
                else:
                    # 응답은 왔지만 패턴이 ESC/POS 규격과 다름 → 속도 불일치 가능성
                    return "응답 있음 (속도 불일치)", f"0x{byte:02X} — 인쇄 테스트로 확인 필요"
            return "응답 없음", ""
        except serial.SerialException as e:
            return "포트 접근 불가", str(e)[:60]
        except Exception as e:
            return "오류", str(e)[:60]

    def _update_result(self, row, tag, pct):
        self.result_tree.insert("", tk.END, values=row, tags=(tag,) if tag else ())
        self.progress["value"] = pct

    def _scan_done(self, found_list):
        self._scanning = False
        self.scan_btn.config(state=tk.NORMAL)
        self.progress["value"] = 100

        if found_list:
            port, baud = found_list[0]
            self.summary_var.set(
                f"프린터 감지: {port}  |  {baud} bps  "
                "— 위 설정값을 배달의민족, 요기요, 쿠팡이츠 등 사용 프로그램에 입력하세요."
            )
            lines = "\n".join(f"  포트: {p}   통신 속도: {b} bps" for p, b in found_list)
            msg = (
                "프린터를 찾았습니다!\n\n"
                + lines
                + "\n\n위 설정 값을 배달의민족, 요기요, 쿠팡이츠 등\n"
                "사용하시는 프로그램에 입력하여 설정하세요."
            )
            messagebox.showinfo("프린터 감지 완료", msg)
        else:
            self.summary_var.set(
                "자동 감지 실패. 결과 목록에서 [응답 있음] 항목을 선택 후 "
                "[인쇄 테스트]로 직접 확인하세요."
            )

    # ------------------------------------------------------------------
    # 인쇄 테스트 (실제 텍스트 출력으로 속도 확인)
    # ------------------------------------------------------------------
    def _do_print_test(self):
        sel = self.result_tree.selection()
        if not sel:
            messagebox.showwarning("인쇄 테스트", "결과 목록에서 항목을 선택하세요.")
            return
        values = self.result_tree.item(sel[0])["values"]
        port = values[0]
        baud = int(str(values[1]).replace(" bps", "").strip())

        def run():
            try:
                ser = serial.Serial(port, baud, timeout=2, write_timeout=2)
                # ESC/POS 테스트 출력
                try:
                    line_port  = f"PORT  : {port}\n".encode("cp949")
                    line_baud  = f"SPEED : {baud} bps\n".encode("cp949")
                    line_ok    = "[ OK ] 정상 출력이면 이 설정이 맞습니다.\n".encode("cp949")
                    line_guide = "배달의민족/요기요/쿠팡이츠 등에 입력하세요.\n".encode("cp949")
                except Exception:
                    line_port  = f"PORT  : {port}\n".encode("ascii", errors="replace")
                    line_baud  = f"SPEED : {baud} bps\n".encode("ascii", errors="replace")
                    line_ok    = b"[ OK ] Normal Output\n"
                    line_guide = b"Set this value in your delivery app.\n"

                payload = (
                    b'\x1b\x40'           # ESC @  - 초기화
                    b'\x1b\x61\x01'       # ESC a 1 - 가운데 정렬
                    b'=== Print Test ===\n'
                    b'\x1b\x61\x00'       # ESC a 0 - 왼쪽 정렬
                    + line_port
                    + line_baud
                    + b'\n'
                    + line_ok
                    + line_guide
                    + b'\n\n\n'
                    + b'\x1d\x56\x42\x00'  # GS V B 0 - 부분 절단
                )
                ser.write(payload)
                ser.close()
                self.root.after(0, lambda: messagebox.showinfo(
                    "인쇄 테스트",
                    f"테스트 출력을 전송했습니다.\n\n"
                    f"PORT: {port}    SPEED: {baud} bps\n\n"
                    "영수증 글씨가 정상이면 → 이 설정이 맞습니다.\n"
                    "글씨가 깨지면 → 다른 속도 항목을 선택해 다시 테스트하세요."
                ))
            except Exception as e:
                err = str(e)
                self.root.after(0, lambda: messagebox.showerror("인쇄 테스트 오류", err))

        threading.Thread(target=run, daemon=True).start()


def main():
    root = tk.Tk()
    SerialCheckerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
