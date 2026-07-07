import os
import requests
from PyQt5.QtCore import QThread, pyqtSignal
import yt_dlp

class VideoInfoWorker(QThread):
    """
    유튜브 URL에서 비디오 정보를 추출하는 비동기 워커 스레드
    """
    info_extracted = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=False)
                
                # 포맷 목록 필터링 (비디오+오디오 통합 및 중요 화질 위주)
                formats = info.get('formats', [])
                available_formats = []
                
                # 화질 정보 및 오디오 추출
                # 일반적인 mp4/webm 포맷에서 해상도와 포맷 ID 추출
                for f in formats:
                    # 비디오와 오디오가 모두 들어있는 포맷(주로 360p, 720p 등) 및 개별 고화질 포맷 추출
                    ext = f.get('ext')
                    acodec = f.get('acodec')
                    vcodec = f.get('vcodec')
                    
                    # 오디오 전용
                    if vcodec == 'none' and acodec != 'none':
                        abr = f.get('abr', 0)
                        available_formats.append({
                            'format_id': f.get('format_id'),
                            'resolution': f'Audio Only ({abr}kbps)',
                            'ext': ext,
                            'note': '오디오 전용'
                        })
                    # 비디오 (소리 유무 상관없이 해상도가 유효한 것)
                    elif vcodec != 'none':
                        res = f.get('resolution') or f'{f.get("width")}x{f.get("height")}'
                        if f.get('height'):
                            fps = f.get('fps', '')
                            fps_str = f' {fps}fps' if fps else ''
                            note = f.get('format_note', '')
                            note_str = f' ({note})' if note else ''
                            
                            # 비디오 화질별 정리
                            available_formats.append({
                                'format_id': f.get('format_id'),
                                'resolution': f'{f.get("height")}p{fps_str}',
                                'ext': ext,
                                'note': f'{res}{note_str}'
                            })
                
                # 중복 화질 제거 및 정렬
                seen = set()
                unique_formats = []
                for f in available_formats:
                    # 화질 라벨을 기준으로 중복 처리
                    label = f'{f["resolution"]} ({f["ext"]})'
                    if label not in seen:
                        seen.add(label)
                        unique_formats.append(f)

                # 최신 순 혹은 해상도 높은 순 정렬을 시도하지만, 오디오를 가장 아래로 보냄
                def format_sort_key(x):
                    res = x['resolution']
                    if 'Audio' in res:
                        return -1
                    try:
                        # 숫자(해상도 p)만 추출하여 정렬 기준 설정
                        num = int(''.join(filter(str.isdigit, res)))
                        return num
                    except ValueError:
                        return 0

                unique_formats.sort(key=format_sort_key, reverse=True)

                # 썸네일 이미지 데이터 다운로드
                thumbnail_url = info.get('thumbnail', '')
                thumbnail_data = None
                if thumbnail_url:
                    try:
                        response = requests.get(thumbnail_url, timeout=5)
                        if response.status_code == 200:
                            thumbnail_data = response.content
                    except Exception:
                        pass

                result = {
                    'title': info.get('title', '알 수 없는 제목'),
                    'thumbnail': thumbnail_url,
                    'thumbnail_data': thumbnail_data,
                    'duration': info.get('duration', 0),
                    'uploader': info.get('uploader', '알 수 없는 업로더'),
                    'formats': unique_formats,
                    'url': self.url
                }
                self.info_extracted.emit(result)
        except Exception as e:
            self.error_occurred.emit(str(e))


class DownloadWorker(QThread):
    """
    비디오/오디오 다운로드를 처리하는 비동기 워커 스레드
    """
    progress_updated = pyqtSignal(dict)
    finished = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, url, format_id, output_path):
        super().__init__()
        self.url = url
        self.format_id = format_id
        self.output_path = output_path
        self._is_cancelled = False

    def run(self):
        # 다운로드 경로 설정
        if not os.path.exists(self.output_path):
            os.makedirs(self.output_path)

        # yt-dlp 옵션
        # 고화질 비디오(비디오 포맷 + 최고음질 오디오 병합) 처리
        # 만약 포맷이 Audio Only인 경우 오디오만 추출
        if 'Audio Only' in self.format_id or self.format_id == 'audio':
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': os.path.join(self.output_path, '%(title)s.%(ext)s'),
                'progress_hooks': [self.progress_hook],
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
            }
        else:
            # 선택한 포맷 ID에 최고 오디오(bestaudio)를 병합하도록 설정
            # yt-dlp는 'format_id+bestaudio' 형식을 지원함
            ydl_opts = {
                'format': f'{self.format_id}+bestaudio/best',
                'outtmpl': os.path.join(self.output_path, '%(title)s.%(ext)s'),
                'progress_hooks': [self.progress_hook],
                # 병합을 위해 ffmpeg 경로를 지정할 수 있게 함 (기본 환경 변수 또는 패키지 내장 처리)
                'merge_output_format': 'mp4',
            }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # 다운로드 시작
                info = ydl.extract_info(self.url, download=True)
                filename = ydl.prepare_filename(info)
                # 만약 mp4로 병합되었거나 mp3로 변환된 경우 확장자 보정
                base, _ = os.path.splitext(filename)
                if 'Audio Only' in self.format_id or self.format_id == 'audio':
                    final_path = f"{base}.mp3"
                else:
                    final_path = f"{base}.mp4"
                
                if not os.path.exists(final_path) and os.path.exists(filename):
                    final_path = filename
                
                if self._is_cancelled:
                    self.finished.emit("다운로드가 취소되었습니다.")
                else:
                    self.finished.emit(f"다운로드 완료: {os.path.basename(final_path)}")
        except Exception as e:
            if self._is_cancelled:
                self.finished.emit("다운로드가 취소되었습니다.")
            else:
                self.error_occurred.emit(str(e))

    def cancel(self):
        self._is_cancelled = True
        # 백그라운드 스레드 강제 종료는 권장되지 않으므로 yt-dlp 작업 취소 플래그를 처리할 방법을 간접 제공

    def progress_hook(self, d):
        if self._is_cancelled:
            # 예외를 발생시켜 yt-dlp 다운로드를 중단시킴
            raise Exception("다운로드 취소됨")

        if d['status'] == 'downloading':
            total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded_bytes = d.get('downloaded_bytes', 0)
            
            percent = 0
            if total_bytes > 0:
                percent = int(downloaded_bytes / total_bytes * 100)
            else:
                # 스트리밍 등의 이유로 크기를 바로 알 수 없을 때 문자열 파싱 시도
                percent_str = d.get('_percent_str', '0%').strip()
                try:
                    percent = int(float(percent_str.replace('%', '')))
                except ValueError:
                    percent = 0

            speed = d.get('speed', 0) # bytes/sec
            speed_str = "0 KB/s"
            if speed:
                if speed > 1024 * 1024:
                    speed_str = f"{speed / (1024 * 1024):.2f} MB/s"
                else:
                    speed_str = f"{speed / 1024:.2f} KB/s"

            eta = d.get('eta', 0)
            eta_str = f"{eta}초" if eta else "계산 중"
            if eta and eta > 60:
                eta_str = f"{eta // 60}분 {eta % 60}초"

            self.progress_updated.emit({
                'percent': percent,
                'speed': speed_str,
                'eta': eta_str,
                'downloaded': downloaded_bytes,
                'total': total_bytes,
                'status': 'downloading'
            })
        elif d['status'] == 'finished':
            self.progress_updated.emit({
                'percent': 100,
                'speed': '0 KB/s',
                'eta': '완료',
                'status': 'finished'
            })
