import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
import shutil
from datetime import datetime
from PIL import Image
from PIL.ExifTags import TAGS
import threading

class PhotoOrganizer:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("사진 날짜별 자동 분류 프로그램")
        self.root.geometry("600x500")
        self.root.resizable(True, True)
        
        self.selected_folder = ""
        self.photo_extensions = {'.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp', '.gif', '.webp', '.heic', '.raw', '.cr2', '.nef', '.arw', '.dng'}
        self.setup_ui()
    
    def setup_ui(self):
        # 메인 프레임
        main_frame = tk.Frame(self.root, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 제목
        title_label = tk.Label(main_frame, text="📸 사진 날짜별 `자동 분류 프로그램", 
                              font=("맑은 고딕", 16, "bold"))
        title_label.pack(pady=(0, 10))
        
        # 설명
        desc_label = tk.Label(main_frame, 
                             text="사진이 있는 폴더를 선택하면 촬영 날짜에 따라 연도/월별로 자동 분류합니다",
                             font=("맑은 고딕", 10), fg="gray")
        desc_label.pack(pady=(0, 20))
        
        # 폴더 선택 버튼
        select_button = tk.Button(main_frame, text="📁 사진 폴더 선택", 
                                 font=("맑은 고딕", 12),
                                 bg="#4CAF50", fg="white",
                                 padx=20, pady=10,
                                 command=self.select_folder)
        select_button.pack(pady=10)
        
        # 선택된 폴더 정보
        self.folder_info_frame = tk.LabelFrame(main_frame, text="선택된 폴더 정보", 
                                              font=("맑은 고딕", 10, "bold"))
        self.folder_info_frame.pack(fill=tk.BOTH, expand=True, pady=20)
        
        self.folder_path_label = tk.Label(self.folder_info_frame, text="폴더가 선택되지 않았습니다", 
                                         font=("맑은 고딕", 9), fg="gray", wraplength=500, justify=tk.LEFT)
        self.folder_path_label.pack(anchor=tk.W, padx=10, pady=10)
        
        # 진행 상황 표시
        self.progress_frame = tk.LabelFrame(main_frame, text="작업 진행 상황", 
                                           font=("맑은 고딕", 10, "bold"))
        self.progress_frame.pack(fill=tk.X, pady=(0, 20))
        
        self.progress_bar = ttk.Progressbar(self.progress_frame, mode='determinate')
        self.progress_bar.pack(fill=tk.X, padx=10, pady=(10, 5))
        
        self.status_label = tk.Label(self.progress_frame, text="대기 중...", 
                                    font=("맑은 고딕", 9))
        self.status_label.pack(padx=10, pady=(0, 10))
        
        # 버튼 프레임
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        self.organize_button = tk.Button(button_frame, text="🗂️ 사진 분류 시작", 
                                        font=("맑은 고딕", 11),
                                        bg="#FF9800", fg="white",
                                        padx=20, pady=8,
                                        state=tk.DISABLED,
                                        command=self.start_organizing)
        self.organize_button.pack(side=tk.LEFT)
        
        self.preview_button = tk.Button(button_frame, text="👀 미리보기", 
                                       font=("맑은 고딕", 11),
                                       bg="#2196F3", fg="white",
                                       padx=20, pady=8,
                                       state=tk.DISABLED,
                                       command=self.preview_organization)
        self.preview_button.pack(side=tk.LEFT, padx=(10, 0))
        
        exit_button = tk.Button(button_frame, text="종료", 
                               font=("맑은 고딕", 11),
                               bg="#f44336", fg="white",
                               padx=20, pady=8,
                               command=self.root.quit)
        exit_button.pack(side=tk.RIGHT)
    
    def select_folder(self):
        """사진 폴더 선택"""
        folder_path = filedialog.askdirectory(
            title="사진이 있는 폴더를 선택하세요",
            initialdir=os.getcwd()
        )
        
        if folder_path:
            self.selected_folder = folder_path
            self.analyze_folder()
    
    def analyze_folder(self):
        """선택된 폴더 분석"""
        if not self.selected_folder:
            return
        
        try:
            # 모든 파일 찾기
            all_files = []
            photo_files = []
            
            for root, dirs, files in os.walk(self.selected_folder):
                for file in files:
                    file_path = os.path.join(root, file)
                    all_files.append(file_path)
                    
                    # 사진 파일인지 확인
                    if os.path.splitext(file)[1].lower() in self.photo_extensions:
                        photo_files.append(file_path)
            
            # 폴더 정보 업데이트
            info_text = f"📍 경로: {self.selected_folder}\n"
            info_text += f"📄 전체 파일: {len(all_files)}개\n"
            info_text += f"📸 사진 파일: {len(photo_files)}개"
            
            self.folder_path_label.config(text=info_text, fg="black")
            
            if photo_files:
                self.organize_button.config(state=tk.NORMAL)
                self.preview_button.config(state=tk.NORMAL)
                self.status_label.config(text=f"분류할 사진 {len(photo_files)}개를 찾았습니다.")
            else:
                self.organize_button.config(state=tk.DISABLED)
                self.preview_button.config(state=tk.DISABLED)
                self.status_label.config(text="사진 파일을 찾을 수 없습니다.")
                
        except Exception as e:
            messagebox.showerror("오류", f"폴더 분석 중 오류가 발생했습니다: {str(e)}")
    
    def get_photo_date(self, image_path):
        """사진의 촬영 날짜 추출"""
        try:
            with Image.open(image_path) as image:
                # EXIF 데이터에서 촬영 날짜 찾기
                exifdata = image.getexif()
                if exifdata:
                    for tag_id in exifdata:
                        tag = TAGS.get(tag_id, tag_id)
                        data = exifdata.get(tag_id)
                        
                        # 촬영 날짜 태그들 확인
                        if tag in ["DateTimeOriginal", "DateTime", "DateTimeDigitized"]:
                            try:
                                # EXIF 날짜 형식: "YYYY:MM:DD HH:MM:SS"
                                return datetime.strptime(str(data), "%Y:%m:%d %H:%M:%S")
                            except:
                                continue
                
                # EXIF에서 날짜를 찾지 못하면 파일 수정 날짜 사용
                return datetime.fromtimestamp(os.path.getmtime(image_path))
                
        except Exception:
            # 이미지를 열 수 없으면 파일 수정 날짜 사용
            return datetime.fromtimestamp(os.path.getmtime(image_path))
    
    def preview_organization(self):
        """분류 미리보기"""
        if not self.selected_folder:
            return
        
        preview_window = tk.Toplevel(self.root)
        preview_window.title("분류 미리보기")
        preview_window.geometry("500x400")
        
        # 텍스트 위젯과 스크롤바
        text_frame = tk.Frame(preview_window)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        text_widget = tk.Text(text_frame, wrap=tk.WORD)
        scrollbar = tk.Scrollbar(text_frame, orient=tk.VERTICAL, command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)
        
        text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 분류 정보 수집
        organization_plan = {}
        
        for root, dirs, files in os.walk(self.selected_folder):
            for file in files:
                if os.path.splitext(file)[1].lower() in self.photo_extensions:
                    file_path = os.path.join(root, file)
                    photo_date = self.get_photo_date(file_path)
                    
                    year = photo_date.year
                    month = photo_date.month
                    
                    if year not in organization_plan:
                        organization_plan[year] = {}
                    if month not in organization_plan[year]:
                        organization_plan[year][month] = []
                    
                    organization_plan[year][month].append(file)
        
        # 미리보기 텍스트 생성
        preview_text = "📋 사진 분류 계획\n\n"
        
        for year in sorted(organization_plan.keys()):
            preview_text += f"📁 {year}년 ({sum(len(files) for files in organization_plan[year].values())}개)\n"
            for month in sorted(organization_plan[year].keys()):
                month_name = f"{month:02d}월"
                file_count = len(organization_plan[year][month])
                preview_text += f"  📁 {month_name} ({file_count}개)\n"
                
                # 처음 3개 파일명만 표시
                for i, filename in enumerate(organization_plan[year][month][:3]):
                    preview_text += f"    📸 {filename}\n"
                if len(organization_plan[year][month]) > 3:
                    preview_text += f"    ... 외 {len(organization_plan[year][month])-3}개\n"
            preview_text += "\n"
        
        text_widget.insert(tk.END, preview_text)
        text_widget.config(state=tk.DISABLED)
    
    def start_organizing(self):
        """사진 분류 시작 (별도 스레드에서 실행)"""
        if not self.selected_folder:
            return
        
        # 확인 대화상자
        result = messagebox.askyesno("확인", 
                                   "사진 분류를 시작하시겠습니까?\n\n" +
                                   "주의: 원본 파일들이 이동됩니다.\n" +
                                   "작업 전 백업을 권장합니다.")
        if not result:
            return
        
        # UI 비활성화
        self.organize_button.config(state=tk.DISABLED)
        self.preview_button.config(state=tk.DISABLED)
        
        # 별도 스레드에서 작업 실행
        thread = threading.Thread(target=self.organize_photos)
        thread.daemon = True
        thread.start()
    
    def organize_photos(self):
        """실제 사진 분류 작업"""
        try:
            # 모든 사진 파일 수집
            photo_files = []
            for root, dirs, files in os.walk(self.selected_folder):
                for file in files:
                    if os.path.splitext(file)[1].lower() in self.photo_extensions:
                        photo_files.append(os.path.join(root, file))
            
            total_files = len(photo_files)
            moved_count = 0
            error_count = 0
            
            self.progress_bar.config(maximum=total_files)
            
            for i, file_path in enumerate(photo_files):
                try:
                    # 진행 상황 업데이트
                    self.root.after(0, lambda: self.progress_bar.config(value=i))
                    self.root.after(0, lambda f=os.path.basename(file_path): 
                                  self.status_label.config(text=f"처리 중: {f}"))
                    
                    # 촬영 날짜 추출
                    photo_date = self.get_photo_date(file_path)
                    year = photo_date.year
                    month = photo_date.month
                    
                    # 목적지 폴더 생성
                    year_folder = os.path.join(self.selected_folder, str(year))
                    month_folder = os.path.join(year_folder, f"{month:02d}월")
                    
                    os.makedirs(month_folder, exist_ok=True)
                    
                    # 파일 이동
                    filename = os.path.basename(file_path)
                    destination = os.path.join(month_folder, filename)
                    
                    # 같은 이름의 파일이 있으면 번호 추가
                    counter = 1
                    original_destination = destination
                    while os.path.exists(destination):
                        name, ext = os.path.splitext(filename)
                        new_filename = f"{name}_{counter}{ext}"
                        destination = os.path.join(month_folder, new_filename)
                        counter += 1
                    
                    # 파일이 이미 올바른 위치에 있는지 확인
                    if os.path.abspath(file_path) != os.path.abspath(destination):
                        shutil.move(file_path, destination)
                        moved_count += 1
                    
                except Exception as e:
                    print(f"파일 처리 오류 {file_path}: {str(e)}")
                    error_count += 1
            
            # 작업 완료
            self.root.after(0, lambda: self.progress_bar.config(value=total_files))
            self.root.after(0, lambda: self.status_label.config(
                text=f"완료! 이동: {moved_count}개, 오류: {error_count}개"))
            
            # 완료 메시지
            self.root.after(0, lambda: messagebox.showinfo("완료", 
                f"사진 분류가 완료되었습니다!\n\n" +
                f"총 {total_files}개 파일 중\n" +
                f"✅ 성공: {moved_count}개\n" +
                f"❌ 오류: {error_count}개"))
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("오류", 
                f"사진 분류 중 오류가 발생했습니다: {str(e)}"))
        
        finally:
            # UI 다시 활성화
            self.root.after(0, lambda: self.organize_button.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.preview_button.config(state=tk.NORMAL))
    
    def run(self):
        """프로그램 실행"""
        self.root.mainloop()

def main():
    """메인 함수"""
    print("사진 날짜별 자동 분류 프로그램을 시작합니다...")
    
    try:
        app = PhotoOrganizer()
        app.run()
    except ImportError as e:
        print("필요한 라이브러리가 설치되어 있지 않습니다.")
        print("다음 명령어로 설치해주세요:")
        print("pip install Pillow")
    except Exception as e:
        print(f"프로그램 실행 중 오류가 발생했습니다: {str(e)}")

if __name__ == "__main__":
    main()