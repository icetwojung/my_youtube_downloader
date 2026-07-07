import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLineEdit, QPushButton, QLabel, 
                             QComboBox, QFileDialog, QProgressBar, QMessageBox, 
                             QFrame)
from PyQt5.QtGui import QPixmap, QImage, QIcon, QFont
from PyQt5.QtCore import Qt, pyqtSlot

# 내부 스레드 모듈 임포트
from worker import VideoInfoWorker, DownloadWorker

QSS_STYLE = """
/* 전체 윈도우 스타일 */
QMainWindow {
    background-color: #0f0f1c;
}

QWidget {
    font-family: 'Malgun Gothic', 'Segoe UI', 'Arial', sans-serif;
    color: #e0e0ed;
}

/* 메인 컨테이너 프레임 */
#MainFrame {
    background-color: #15152a;
    border-radius: 16px;
    border: 1px solid #232345;
}

/* 헤더 제목 */
#HeaderTitle {
    font-size: 22px;
    font-weight: bold;
    color: #ffffff;
    margin-bottom: 5px;
}

#HeaderSubtitle {
    font-size: 12px;
    color: #8c8caf;
}

/* 입력 필드 */
QLineEdit {
    background-color: #1e1e38;
    border: 2px solid #2b2b54;
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 13px;
    color: #ffffff;
}

QLineEdit:focus {
    border: 2px solid #89b4fa;
    background-color: #242448;
}

/* 분석 버튼 */
#SearchButton {
    background-color: #2b2b54;
    color: #ffffff;
    border: 1px solid #3d3d75;
    border-radius: 10px;
    font-weight: bold;
    font-size: 13px;
    padding: 10px 20px;
}

#SearchButton:hover {
    background-color: #3d3d75;
    border: 1px solid #89b4fa;
}

#SearchButton:pressed {
    background-color: #242448;
}

/* 다운로드 관련 핵심 버튼 */
#DownloadButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #89b4fa, stop:1 #b4befe);
    color: #0f0f1c;
    border: none;
    border-radius: 10px;
    font-weight: bold;
    font-size: 14px;
    padding: 12px 24px;
}

#DownloadButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #a6e3a1, stop:1 #89b4fa);
}

#DownloadButton:pressed {
    background: #89b4fa;
}

#DownloadButton:disabled {
    background: #2b2b40;
    color: #6c6c8c;
}

#CancelButton {
    background-color: #f38ba8;
    color: #0f0f1c;
    border: none;
    border-radius: 10px;
    font-weight: bold;
    font-size: 13px;
    padding: 10px 18px;
}

#CancelButton:hover {
    background-color: #e07a97;
}

#BrowseButton {
    background-color: #2b2b54;
    border: 1px solid #3d3d75;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 12px;
}

#BrowseButton:hover {
    background-color: #3d3d75;
}

/* 콤보박스 */
QComboBox {
    background-color: #1e1e38;
    border: 2px solid #2b2b54;
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 13px;
    color: #ffffff;
    min-width: 180px;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 25px;
    border-left-width: 0px;
}

QComboBox QAbstractItemView {
    background-color: #1e1e38;
    border: 2px solid #2b2b54;
    selection-background-color: #89b4fa;
    selection-color: #0f0f1c;
    color: #ffffff;
}

/* 프로그레스 바 */
QProgressBar {
    border: none;
    border-radius: 8px;
    background-color: #1e1e38;
    text-align: center;
    color: #ffffff;
    font-weight: bold;
    height: 16px;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #cba6f7, stop:1 #89b4fa);
    border-radius: 8px;
}

/* 비디오 정보 카드 프레임 */
#InfoFrame {
    background-color: #1a1a35;
    border-radius: 12px;
    border: 1px solid #28284f;
    padding: 15px;
}

/* 레이블 */
#VideoTitleLabel {
    font-size: 14px;
    font-weight: bold;
    color: #ffffff;
}

#VideoMetaLabel {
    font-size: 12px;
    color: #a6adc8;
}

#ProgressInfoLabel {
    font-size: 12px;
    color: #bac2de;
}

#StatusLabel {
    font-size: 13px;
    font-weight: bold;
    color: #f9e2af;
}
"""

class YoutubeDownloaderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YouTube Premium Downloader (한국어 버전)")
        self.resize(750, 580)
        self.setup_ui()
        
        # 기본 다운로드 저장 경로 설정 (사용자의 다운로드 폴더 기본값)
        default_dir = os.path.join(os.path.expanduser('~'), 'Downloads')
        self.path_input.setText(default_dir)
        
        # 워커 참조 저장 변수
        self.info_worker = None
        self.download_worker = None
        self.video_info = None

    def setup_ui(self):
        # 중앙 위젯
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        
        # 메인 레이아웃 (여백 조절로 프리미엄 감성 강조)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # 메인 프레임 컨테이너
        container_frame = QFrame()
        container_frame.setObjectName("MainFrame")
        container_layout = QVBoxLayout(container_frame)
        container_layout.setContentsMargins(25, 25, 25, 25)
        container_layout.setSpacing(20)
        
        # 1. 헤더 영역
        header_layout = QVBoxLayout()
        header_title = QLabel("🎬 YouTube Premium Downloader")
        header_title.setObjectName("HeaderTitle")
        header_subtitle = QLabel("원하는 동영상 또는 오디오의 URL을 입력하여 간편하고 빠르게 고화질로 저장하세요.")
        header_subtitle.setObjectName("HeaderSubtitle")
        header_layout.addWidget(header_title)
        header_layout.addWidget(header_subtitle)
        container_layout.addLayout(header_layout)
        
        # 2. URL 입력 및 분석 영역
        url_layout = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("여기에 YouTube 동영상 또는 재생목록 링크를 입력하세요...")
        
        self.analyze_btn = QPushButton("링크 분석")
        self.analyze_btn.setObjectName("SearchButton")
        self.analyze_btn.clicked.connect(self.start_analyze)
        
        url_layout.addWidget(self.url_input)
        url_layout.addWidget(self.analyze_btn)
        container_layout.addLayout(url_layout)
        
        # 3. 비디오 정보 표시 카드 (기본적으로 숨김 처리하거나 플레이스홀더를 보여줌)
        self.info_frame = QFrame()
        self.info_frame.setObjectName("InfoFrame")
        self.info_frame.setVisible(False)  # 정보 분석 완료 시에만 노출
        info_layout = QHBoxLayout(self.info_frame)
        
        # 썸네일 이미지 영역
        self.thumbnail_label = QLabel()
        self.thumbnail_label.setFixedSize(180, 101) # 16:9 비율 유지
        self.thumbnail_label.setScaledContents(True)
        self.thumbnail_label.setStyleSheet("border-radius: 6px; background-color: #111122; border: 1px solid #2b2b54;")
        info_layout.addWidget(self.thumbnail_label)
        
        # 비디오 세부 정보 및 선택 영역
        detail_layout = QVBoxLayout()
        detail_layout.setSpacing(6)
        
        self.title_label = QLabel("동영상 제목")
        self.title_label.setObjectName("VideoTitleLabel")
        self.title_label.setWordWrap(True)
        
        self.meta_label = QLabel("채널: - | 재생 시간: -")
        self.meta_label.setObjectName("VideoMetaLabel")
        
        # 화질/포맷 선택 레이아웃
        format_layout = QHBoxLayout()
        format_title = QLabel("다운로드 화질 선택:")
        format_title.setObjectName("VideoMetaLabel")
        self.format_combo = QComboBox()
        format_layout.addWidget(format_title)
        format_layout.addWidget(self.format_combo)
        format_layout.addStretch()
        
        detail_layout.addWidget(self.title_label)
        detail_layout.addWidget(self.meta_label)
        detail_layout.addLayout(format_layout)
        
        info_layout.addLayout(detail_layout, 1)
        container_layout.addWidget(self.info_frame)
        
        # 4. 저장 폴더 설정 영역
        path_layout = QHBoxLayout()
        path_label = QLabel("저장 위치:")
        path_label.setObjectName("VideoMetaLabel")
        self.path_input = QLineEdit()
        self.path_input.setReadOnly(True)
        self.browse_btn = QPushButton("찾아보기")
        self.browse_btn.setObjectName("BrowseButton")
        self.browse_btn.clicked.connect(self.browse_directory)
        
        path_layout.addWidget(path_label)
        path_layout.addWidget(self.path_input)
        path_layout.addWidget(self.browse_btn)
        container_layout.addLayout(path_layout)
        
        # 5. 다운로드 실행 & 진행률 표시 영역
        control_layout = QHBoxLayout()
        self.download_btn = QPushButton("📥 다운로드 시작")
        self.download_btn.setObjectName("DownloadButton")
        self.download_btn.setEnabled(False) # 분석 완료 시 켜짐
        self.download_btn.clicked.connect(self.start_download)
        
        self.cancel_btn = QPushButton("취소")
        self.cancel_btn.setObjectName("CancelButton")
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self.cancel_download)
        
        control_layout.addWidget(self.download_btn, 1)
        control_layout.addWidget(self.cancel_btn)
        container_layout.addLayout(control_layout)
        
        # 진행 바 및 수치 상태 정보
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        container_layout.addWidget(self.progress_bar)
        
        self.status_layout = QHBoxLayout()
        self.status_label = QLabel("상태: URL을 입력하고 분석을 진행하세요.")
        self.status_label.setObjectName("StatusLabel")
        self.progress_info_label = QLabel("")
        self.progress_info_label.setObjectName("ProgressInfoLabel")
        self.status_layout.addWidget(self.status_label)
        self.status_layout.addStretch()
        self.status_layout.addWidget(self.progress_info_label)
        container_layout.addLayout(self.status_layout)
        
        main_layout.addWidget(container_frame)
        
        # QSS 스타일 로드
        self.setStyleSheet(QSS_STYLE)

    def browse_directory(self):
        directory = QFileDialog.getExistingDirectory(self, "다운로드 저장 폴더 선택", self.path_input.text())
        if directory:
            self.path_input.setText(directory)

    def start_analyze(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "입력 오류", "분석할 YouTube URL을 입력해 주세요.")
            return
            
        self.status_label.setText("상태: 동영상 정보를 분석 중입니다...")
        self.status_label.setStyleSheet("color: #f9e2af;") # 노란색 피드백
        self.analyze_btn.setEnabled(False)
        self.url_input.setEnabled(False)
        self.download_btn.setEnabled(False)
        self.info_frame.setVisible(False)
        
        # 백그라운드 정보 추출 스레드 실행
        self.info_worker = VideoInfoWorker(url)
        self.info_worker.info_extracted.connect(self.on_info_extracted)
        self.info_worker.error_occurred.connect(self.on_info_error)
        self.info_worker.start()

    @pyqtSlot(dict)
    def on_info_extracted(self, info):
        self.video_info = info
        self.analyze_btn.setEnabled(True)
        self.url_input.setEnabled(True)
        self.download_btn.setEnabled(True)
        
        # 비디오 정보 카드 노출 및 바인딩
        self.info_frame.setVisible(True)
        self.title_label.setText(info['title'])
        
        # 재생시간 시간 포맷팅 (hh:mm:ss 또는 mm:ss)
        duration_sec = info['duration']
        if duration_sec:
            hours = duration_sec // 3600
            minutes = (duration_sec % 3600) // 60
            seconds = duration_sec % 60
            if hours > 0:
                duration_str = f"{hours}시간 {minutes}분 {seconds}초"
            else:
                duration_str = f"{minutes}분 {seconds}초"
        else:
            duration_str = "실시간 스트리밍 또는 정보 없음"
            
        self.meta_label.setText(f"채널: {info['uploader']}  |  길이: {duration_str}")
        
        # 썸네일 세팅
        if info['thumbnail_data']:
            image = QImage()
            image.loadFromData(info['thumbnail_data'])
            self.thumbnail_label.setPixmap(QPixmap.fromImage(image))
        else:
            # 썸네일 다운로드 실패 시 혹은 데이터 없는 경우 기본 색상 플레이스홀더
            self.thumbnail_label.setText("썸네일 없음")
            
        # 화질 콤보박스 세팅
        self.format_combo.clear()
        
        # '최고 화질 병합' 디폴트 항목 추가
        self.format_combo.addItem("🎬 최고 화질 자동 병합 (추천)", "bestvideo")
        self.format_combo.addItem("🎵 오디오만 추출 (MP3)", "audio")
        
        for f in info['formats']:
            label = f"{f['resolution']} ({f['ext']}) - {f['note']}"
            self.format_combo.addItem(label, f['format_id'])
            
        self.status_label.setText("상태: 분석 완료! 다운로드 화질을 선택 후 시작을 누르세요.")
        self.status_label.setStyleSheet("color: #a6e3a1;") # 초록색 피드백

    @pyqtSlot(str)
    def on_info_error(self, err_msg):
        self.analyze_btn.setEnabled(True)
        self.url_input.setEnabled(True)
        self.status_label.setText("상태: 분석 실패. URL을 다시 확인해 주세요.")
        self.status_label.setStyleSheet("color: #f38ba8;") # 빨간색 피드백
        QMessageBox.critical(self, "분석 오류", f"비디오 정보를 추출하는 도중 오류가 발생했습니다:\n{err_msg}")

    def start_download(self):
        if not self.video_info:
            return
            
        url = self.video_info['url']
        # 콤보박스에서 선택된 format_id 가져오기
        format_id = self.format_combo.currentData()
        output_path = self.path_input.text().strip()
        
        if not output_path:
            QMessageBox.warning(self, "저장 경로 오류", "올바른 다운로드 저장 폴더를 선택해 주세요.")
            return

        self.status_label.setText("상태: 다운로드를 시작하는 중...")
        self.status_label.setStyleSheet("color: #f9e2af;")
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        
        # 버튼 상태 변경
        self.download_btn.setEnabled(False)
        self.analyze_btn.setEnabled(False)
        self.url_input.setEnabled(False)
        self.cancel_btn.setVisible(True)
        self.browse_btn.setEnabled(False)
        
        # 다운로드 스레드 실행
        self.download_worker = DownloadWorker(url, format_id, output_path)
        self.download_worker.progress_updated.connect(self.on_download_progress)
        self.download_worker.finished.connect(self.on_download_finished)
        self.download_worker.error_occurred.connect(self.on_download_error)
        self.download_worker.start()

    @pyqtSlot(dict)
    def on_download_progress(self, progress):
        percent = progress['percent']
        speed = progress['speed']
        eta = progress['eta']
        
        self.progress_bar.setValue(percent)
        
        if progress['status'] == 'downloading':
            self.status_label.setText("상태: 파일 다운로드 중...")
            self.status_label.setStyleSheet("color: #89b4fa;") # 파란색
            self.progress_info_label.setText(f"속도: {speed}  |  남은 시간: {eta}")
        elif progress['status'] == 'finished':
            self.status_label.setText("상태: 다운로드 마치는 중 (인코딩/오디오 병합 중)...")
            self.status_label.setStyleSheet("color: #cba6f7;") # 퍼플색

    @pyqtSlot(str)
    def on_download_finished(self, msg):
        self.reset_ui_after_download()
        self.status_label.setText(f"상태: {msg}")
        self.status_label.setStyleSheet("color: #a6e3a1;")
        QMessageBox.information(self, "완료", msg)

    @pyqtSlot(str)
    def on_download_error(self, err_msg):
        self.reset_ui_after_download()
        self.status_label.setText("상태: 다운로드 도중 에러 발생")
        self.status_label.setStyleSheet("color: #f38ba8;")
        QMessageBox.critical(self, "다운로드 오류", f"다운로드 도중 에러가 발생했습니다:\n{err_msg}")

    def cancel_download(self):
        if self.download_worker:
            self.download_worker.cancel()
            # 스레드가 종료되도록 대기하며 UI 복구
            self.status_label.setText("상태: 다운로드 취소 중...")
            self.status_label.setStyleSheet("color: #f38ba8;")

    def reset_ui_after_download(self):
        self.download_btn.setEnabled(True)
        self.analyze_btn.setEnabled(True)
        self.url_input.setEnabled(True)
        self.cancel_btn.setVisible(False)
        self.browse_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_info_label.setText("")
        self.download_worker = None

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # 윈도우 기본 폰트 크기 및 미적 최적화 설정
    font = QFont("Malgun Gothic", 9)
    app.setFont(font)
    
    window = YoutubeDownloaderApp()
    window.show()
    sys.exit(app.exec_())
