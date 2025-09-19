#!/usr/bin/env python3
"""
HEIC to JPG 자동 변환 프로그램
- 단일 파일 변환
- 폴더 내 모든 HEIC 파일 일괄 변환
- GUI 및 CLI 모드 지원
"""

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import threading

try:
    from PIL import Image
    from pillow_heif import register_heif_opener
    # HEIF 형식 지원을 위해 등록
    register_heif_opener()
    PILLOW_AVAILABLE = True
except ImportError:
    PILLOW_AVAILABLE = False

class HEICConverter:
    def __init__(self):
        self.converted_count = 0
        self.failed_count = 0
        
    def convert_single_file(self, input_path, output_path=None, quality=90):
        """단일 HEIC 파일을 JPG로 변환"""
        try:
            input_path = Path(input_path)
            
            if not input_path.exists():
                raise FileNotFoundError(f"파일을 찾을 수 없습니다: {input_path}")
            
            if output_path is None:
                output_path = input_path.with_suffix('.jpg')
            else:
                output_path = Path(output_path)
            
            # HEIC 파일 열기
            with Image.open(input_path) as img:
                # EXIF 정보 보존
                exif_data = img.getexif() if hasattr(img, 'getexif') else None
                
                # RGB 모드로 변환 (JPG는 RGB만 지원)
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # JPG로 저장
                save_kwargs = {'format': 'JPEG', 'quality': quality, 'optimize': True}
                if exif_data:
                    save_kwargs['exif'] = exif_data
                
                img.save(output_path, **save_kwargs)
            
            self.converted_count += 1
            return True, f"변환 완료: {output_path}"
            
        except Exception as e:
            self.failed_count += 1
            return False, f"변환 실패 ({input_path}): {str(e)}"
    
    def convert_folder(self, folder_path, output_folder=None, quality=90, progress_callback=None):
        """폴더 내 모든 HEIC 파일을 일괄 변환"""
        folder_path = Path(folder_path)
        
        if not folder_path.exists():
            return False, "폴더를 찾을 수 없습니다."
        
        # HEIC 파일 목록 찾기
        heic_files = []
        for ext in ['*.heic', '*.HEIC', '*.heif', '*.HEIF']:
            heic_files.extend(folder_path.glob(ext))
        
        if not heic_files:
            return False, "HEIC 파일을 찾을 수 없습니다."
        
        # 출력 폴더 설정
        if output_folder is None:
            output_folder = folder_path / "converted_jpg"
        else:
            output_folder = Path(output_folder)
        
        output_folder.mkdir(exist_ok=True)
        
        total_files = len(heic_files)
        results = []
        
        for i, heic_file in enumerate(heic_files):
            output_file = output_folder / f"{heic_file.stem}.jpg"
            success, message = self.convert_single_file(heic_file, output_file, quality)
            results.append((success, message))
            
            # 진행률 콜백 호출
            if progress_callback:
                progress = int((i + 1) / total_files * 100)
                progress_callback(progress, message)
        
        return True, f"변환 완료: {self.converted_count}개 성공, {self.failed_count}개 실패"

class HEICConverterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("HEIC to JPG 변환기")
        self.root.geometry("600x500")
        self.root.resizable(True, True)
        
        self.converter = HEICConverter()
        self.setup_ui()
        
    def setup_ui(self):
        # 메인 프레임
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 제목
        title_label = ttk.Label(main_frame, text="HEIC to JPG 변환기", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # 단일 파일 변환 섹션
        file_frame = ttk.LabelFrame(main_frame, text="단일 파일 변환", padding="10")
        file_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.file_path = tk.StringVar()
        ttk.Label(file_frame, text="HEIC 파일:").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(file_frame, textvariable=self.file_path, width=50).grid(row=0, column=1, padx=(5, 5))
        ttk.Button(file_frame, text="찾아보기", 
                  command=self.browse_file).grid(row=0, column=2)
        
        ttk.Button(file_frame, text="변환하기", 
                  command=self.convert_single_file).grid(row=1, column=1, pady=(10, 0))
        
        # 폴더 변환 섹션
        folder_frame = ttk.LabelFrame(main_frame, text="폴더 일괄 변환", padding="10")
        folder_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.folder_path = tk.StringVar()
        ttk.Label(folder_frame, text="폴더:").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(folder_frame, textvariable=self.folder_path, width=50).grid(row=0, column=1, padx=(5, 5))
        ttk.Button(folder_frame, text="찾아보기", 
                  command=self.browse_folder).grid(row=0, column=2)
        
        ttk.Button(folder_frame, text="일괄 변환", 
                  command=self.convert_folder).grid(row=1, column=1, pady=(10, 0))
        
        # 품질 설정
        quality_frame = ttk.Frame(main_frame)
        quality_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(quality_frame, text="JPG 품질:").grid(row=0, column=0, sticky=tk.W)
        self.quality_var = tk.IntVar(value=90)
        quality_scale = ttk.Scale(quality_frame, from_=10, to=100, 
                                 variable=self.quality_var, orient=tk.HORIZONTAL)
        quality_scale.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(5, 5))
        
        self.quality_label = ttk.Label(quality_frame, text="90%")
        self.quality_label.grid(row=0, column=2)
        quality_scale.configure(command=self.update_quality_label)
        
        # 진행률 바
        self.progress = ttk.Progressbar(main_frame, length=400, mode='determinate')
        self.progress.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 결과 텍스트 영역
        result_frame = ttk.LabelFrame(main_frame, text="변환 결과", padding="5")
        result_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.result_text = tk.Text(result_frame, height=10, width=70)
        scrollbar = ttk.Scrollbar(result_frame, orient=tk.VERTICAL, command=self.result_text.yview)
        self.result_text.configure(yscrollcommand=scrollbar.set)
        
        self.result_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # 그리드 가중치 설정
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(5, weight=1)
        result_frame.columnconfigure(0, weight=1)
        result_frame.rowconfigure(0, weight=1)
        quality_frame.columnconfigure(1, weight=1)
        
    def update_quality_label(self, value):
        self.quality_label.config(text=f"{int(float(value))}%")
        
    def browse_file(self):
        filename = filedialog.askopenfilename(
            title="HEIC 파일 선택",
            filetypes=[("HEIC files", "*.heic *.HEIC *.heif *.HEIF"), ("All files", "*.*")]
        )
        if filename:
            self.file_path.set(filename)
    
    def browse_folder(self):
        folder = filedialog.askdirectory(title="HEIC 파일이 있는 폴더 선택")
        if folder:
            self.folder_path.set(folder)
    
    def log_result(self, message):
        self.result_text.insert(tk.END, message + "\n")
        self.result_text.see(tk.END)
        self.root.update()
    
    def convert_single_file(self):
        if not self.file_path.get():
            messagebox.showwarning("경고", "파일을 선택해주세요.")
            return
        
        self.result_text.delete(1.0, tk.END)
        self.progress['value'] = 0
        
        def convert():
            success, message = self.converter.convert_single_file(
                self.file_path.get(), quality=self.quality_var.get()
            )
            self.log_result(message)
            self.progress['value'] = 100 if success else 0
            
            if success:
                messagebox.showinfo("성공", "파일 변환이 완료되었습니다!")
            else:
                messagebox.showerror("오류", message)
        
        threading.Thread(target=convert).start()
    
    def convert_folder(self):
        if not self.folder_path.get():
            messagebox.showwarning("경고", "폴더를 선택해주세요.")
            return
        
        self.result_text.delete(1.0, tk.END)
        self.progress['value'] = 0
        
        def progress_callback(progress, message):
            self.progress['value'] = progress
            self.log_result(message)
        
        def convert():
            success, message = self.converter.convert_folder(
                self.folder_path.get(), 
                quality=self.quality_var.get(),
                progress_callback=progress_callback
            )
            self.log_result(f"\n최종 결과: {message}")
            
            if success:
                messagebox.showinfo("완료", message)
            else:
                messagebox.showerror("오류", message)
        
        threading.Thread(target=convert).start()

def check_dependencies():
    """필요한 라이브러리 설치 확인"""
    if not PILLOW_AVAILABLE:
        print("❌ 필요한 라이브러리가 설치되지 않았습니다.")
        print("다음 명령어로 설치해주세요:")
        print("pip install pillow pillow-heif")
        return False
    return True

def cli_mode():
    """명령줄 인터페이스 모드"""
    print("=== HEIC to JPG 변환기 (CLI 모드) ===")
    
    if not check_dependencies():
        return
    
    converter = HEICConverter()
    
    while True:
        print("\n1. 단일 파일 변환")
        print("2. 폴더 일괄 변환")
        print("3. 종료")
        
        choice = input("선택하세요 (1-3): ").strip()
        
        if choice == '1':
            file_path = input("HEIC 파일 경로: ").strip()
            quality = input("JPG 품질 (10-100, 기본값 90): ").strip()
            quality = int(quality) if quality.isdigit() else 90
            
            success, message = converter.convert_single_file(file_path, quality=quality)
            print(message)
            
        elif choice == '2':
            folder_path = input("폴더 경로: ").strip()
            quality = input("JPG 품질 (10-100, 기본값 90): ").strip()
            quality = int(quality) if quality.isdigit() else 90
            
            def progress_callback(progress, message):
                print(f"[{progress}%] {message}")
            
            success, message = converter.convert_folder(
                folder_path, quality=quality, progress_callback=progress_callback
            )
            print(f"\n최종 결과: {message}")
            
        elif choice == '3':
            print("프로그램을 종료합니다.")
            break
        else:
            print("올바른 번호를 입력해주세요.")

def main():
    if not check_dependencies():
        return
    
    # 명령줄 인수가 있으면 CLI 모드, 없으면 GUI 모드
    if len(sys.argv) > 1 and sys.argv[1] == '--cli':
        cli_mode()
    else:
        # GUI 모드
        root = tk.Tk()
        app = HEICConverterGUI(root)
        root.mainloop()

if __name__ == "__main__":
    main()