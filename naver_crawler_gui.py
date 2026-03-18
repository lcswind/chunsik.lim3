import sys
import requests
from bs4 import BeautifulSoup
import time
import webbrowser
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QLineEdit, QSpinBox, QPushButton, QTableWidget, QTableWidgetItem,
                             QTextEdit, QSplitter, QMessageBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor


class CrawlerThread(QThread):
    """크롤링을 별도 스레드에서 실행하는 클래스"""
    
    progress_signal = pyqtSignal(str)  # 진행 상황 메시지
    article_signal = pyqtSignal(dict)  # 기사 정보
    finished_signal = pyqtSignal(int)  # 완료 (기사 수)
    error_signal = pyqtSignal(str)  # 에러 메시지
    
    def __init__(self, query, num_pages):
        super().__init__()
        self.query = query
        self.num_pages = num_pages
        self.articles = []
    
    def run(self):
        """크롤링 실행"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            for page in range(1, self.num_pages + 1):
                try:
                    url = f"https://search.naver.com/search.naver?where=news&query={self.query}&start={page * 10 - 9}"
                    self.progress_signal.emit(f"📄 페이지 {page} 크롤링 중...")
                    
                    response = requests.get(url, headers=headers, timeout=10)
                    response.encoding = 'utf-8'
                    
                    if response.status_code != 200:
                        self.progress_signal.emit(f"⚠️ 페이지 {page} 로드 실패 (상태: {response.status_code})")
                        continue
                    
                    soup = BeautifulSoup(response.text, 'html.parser')
                    article_containers = soup.find_all('div', class_='n8_DDlCjHxLYRO50CY50')
                    
                    if not article_containers:
                        self.progress_signal.emit(f"📭 페이지 {page}에서 기사를 찾을 수 없습니다.")
                        continue
                    
                    for container in article_containers:
                        try:
                            title_span = container.find('span', class_='sds-comps-text-type-headline1')
                            if not title_span:
                                continue
                            
                            title = title_span.get_text(strip=True)
                            
                            link_elem = title_span.find_parent('a')
                            link = link_elem.get('href', '') if link_elem else ''
                            
                            press_elem = container.find('span', class_='sds-comps-profile-info-title-text')
                            press = press_elem.get_text(strip=True) if press_elem else 'Unknown'
                            
                            if title:
                                article = {
                                    'title': title,
                                    'link': link,
                                    'press': press,
                                    'page': page
                                }
                                self.articles.append(article)
                                self.article_signal.emit(article)
                        
                        except Exception as e:
                            continue
                    
                    time.sleep(1)
                
                except requests.exceptions.RequestException as e:
                    self.error_signal.emit(f"요청 에러 (페이지 {page}): {str(e)}")
                except Exception as e:
                    self.error_signal.emit(f"에러 (페이지 {page}): {str(e)}")
            
            self.progress_signal.emit(f"✅ 크롤링 완료! 총 {len(self.articles)}개의 기사를 찾았습니다.")
            self.finished_signal.emit(len(self.articles))
        
        except Exception as e:
            self.error_signal.emit(f"크롤링 중 오류 발생: {str(e)}")


class NaverCrawlerApp(QMainWindow):
    """네이버 뉴스 크롤러 GUI 애플리케이션"""
    
    def __init__(self):
        super().__init__()
        self.articles = []
        self.crawler_thread = None
        self.init_ui()
    
    def init_ui(self):
        """UI 초기화"""
        self.setWindowTitle('🔍 네이버 뉴스 크롤러')
        self.setGeometry(100, 100, 1200, 800)
        
        # 중앙 위젯
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout()
        
        # 1. 검색 옵션 영역
        search_layout = QHBoxLayout()
        
        label_query = QLabel('검색어:')
        self.input_query = QLineEdit()
        self.input_query.setText('주식')
        self.input_query.setPlaceholderText('검색할 키워드를 입력하세요')
        
        label_pages = QLabel('페이지 수:')
        self.spinbox_pages = QSpinBox()
        self.spinbox_pages.setValue(1)
        self.spinbox_pages.setMinimum(1)
        self.spinbox_pages.setMaximum(10)
        
        self.btn_crawl = QPushButton('🚀 크롤링 시작')
        self.btn_crawl.clicked.connect(self.start_crawling)
        self.btn_crawl.setStyleSheet("background-color: #0084ff; color: white; font-weight: bold; padding: 8px;")
        
        search_layout.addWidget(label_query)
        search_layout.addWidget(self.input_query)
        search_layout.addWidget(label_pages)
        search_layout.addWidget(self.spinbox_pages)
        search_layout.addWidget(self.btn_crawl)
        search_layout.addStretch()
        
        main_layout.addLayout(search_layout)
        
        # 2. 메인 콘텐츠 영역 (분할)
        splitter = QSplitter(Qt.Horizontal)
        
        # 2-1. 왼쪽: 로그 영역
        left_widget = QWidget()
        left_layout = QVBoxLayout()
        
        log_label = QLabel('📋 크롤링 로그')
        log_font = QFont()
        log_font.setBold(True)
        log_label.setFont(log_font)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumWidth(300)
        
        left_layout.addWidget(log_label)
        left_layout.addWidget(self.log_text)
        left_widget.setLayout(left_layout)
        
        # 2-2. 오른쪽: 결과 테이블 영역
        right_widget = QWidget()
        right_layout = QVBoxLayout()
        
        table_label = QLabel('📰 크롤링 결과')
        table_label.setFont(log_font)
        
        self.result_table = QTableWidget()
        self.result_table.setColumnCount(3)
        self.result_table.setHorizontalHeaderLabels(['신문사', '제목', '링크'])
        self.result_table.resizeColumnsToContents()
        self.result_table.setColumnWidth(0, 100)
        self.result_table.setColumnWidth(1, 600)
        self.result_table.setColumnWidth(2, 100)
        self.result_table.itemDoubleClicked.connect(self.open_article_link)
        
        right_layout.addWidget(table_label)
        right_layout.addWidget(self.result_table)
        right_widget.setLayout(right_layout)
        
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        
        main_layout.addWidget(splitter)
        
        # 3. 버튼 영역
        button_layout = QHBoxLayout()
        
        self.btn_save = QPushButton('💾 결과 저장 (TXT)')
        self.btn_save.clicked.connect(self.save_results)
        
        self.btn_save_excel = QPushButton('📊 결과 저장 (EXCEL)')
        self.btn_save_excel.clicked.connect(self.save_to_excel)
        self.btn_save_excel.setStyleSheet("background-color: #70ad47; color: white; font-weight: bold; padding: 8px;")
        
        self.btn_clear = QPushButton('🗑️ 초기화')
        self.btn_clear.clicked.connect(self.clear_all)
        
        button_layout.addStretch()
        button_layout.addWidget(self.btn_save)
        button_layout.addWidget(self.btn_save_excel)
        button_layout.addWidget(self.btn_clear)
        
        main_layout.addLayout(button_layout)
        
        central_widget.setLayout(main_layout)
    
    def start_crawling(self):
        """크롤링 시작"""
        query = self.input_query.text().strip()
        if not query:
            QMessageBox.warning(self, '경고', '검색어를 입력하세요.')
            return
        
        num_pages = self.spinbox_pages.value()
        
        # UI 비활성화
        self.btn_crawl.setEnabled(False)
        self.input_query.setEnabled(False)
        self.spinbox_pages.setEnabled(False)
        
        # 테이블 초기화
        self.result_table.setRowCount(0)
        self.articles = []
        self.log_text.clear()
        
        # 크롤러 스레드 시작
        self.crawler_thread = CrawlerThread(query, num_pages)
        self.crawler_thread.progress_signal.connect(self.update_log)
        self.crawler_thread.article_signal.connect(self.add_article_to_table)
        self.crawler_thread.finished_signal.connect(self.crawling_finished)
        self.crawler_thread.error_signal.connect(self.show_error)
        self.crawler_thread.start()
    
    def update_log(self, message):
        """로그 업데이트"""
        self.log_text.append(message)
    
    def add_article_to_table(self, article):
        """테이블에 기사 추가"""
        self.articles.append(article)
        
        row_position = self.result_table.rowCount()
        self.result_table.insertRow(row_position)
        
        # 신문사
        item_press = QTableWidgetItem(article['press'])
        self.result_table.setItem(row_position, 0, item_press)
        
        # 제목
        item_title = QTableWidgetItem(article['title'])
        self.result_table.setItem(row_position, 1, item_title)
        
        # 링크 (클릭 가능하도록 표시)
        item_link = QTableWidgetItem('🔗 열기')
        item_link.setData(Qt.UserRole, article['link'])
        item_link.setForeground(QColor(0, 84, 255))
        self.result_table.setItem(row_position, 2, item_link)
    
    def open_article_link(self, item):
        """기사 링크 열기"""
        if item.column() == 2:
            link = item.data(Qt.UserRole)
            if link:
                webbrowser.open(link)
    
    def crawling_finished(self, count):
        """크롤링 완료"""
        self.btn_crawl.setEnabled(True)
        self.input_query.setEnabled(True)
        self.spinbox_pages.setEnabled(True)
        QMessageBox.information(self, '완료', f'총 {count}개의 기사를 찾았습니다.')
    
    def show_error(self, error_message):
        """에러 메시지 표시"""
        self.update_log(f'❌ {error_message}')
    
    def save_results(self):
        """결과 저장"""
        if not self.articles:
            QMessageBox.warning(self, '경고', '저장할 기사가 없습니다.')
            return
        
        try:
            with open('naver_news_results.txt', 'w', encoding='utf-8') as f:
                f.write(f"=== 네이버 뉴스 크롤링 결과 ===\n")
                f.write(f"검색어: {self.input_query.text()}\n")
                f.write(f"기사 수: {len(self.articles)}\n\n")
                
                for idx, article in enumerate(self.articles, 1):
                    f.write(f"{idx}. [{article['press']}] {article['title']}\n")
                    f.write(f"   링크: {article['link']}\n\n")
            
            QMessageBox.information(self, '성공', '결과가 \"naver_news_results.txt\"에 저장되었습니다.')
        
        except Exception as e:
            QMessageBox.critical(self, '오류', f'저장 중 오류 발생: {str(e)}')
    
    def save_to_excel(self):
        """결과를 엑셀 파일로 저장"""
        if not self.articles:
            QMessageBox.warning(self, '경고', '저장할 기사가 없습니다.')
            return
        
        try:
            # 새 워크북 생성
            wb = Workbook()
            ws = wb.active
            ws.title = '뉴스 크롤링 결과'
            
            # 스타일 정의
            header_font = Font(bold=True, color="FFFFFF", size=12)
            header_fill = PatternFill(start_color="0084FF", end_color="0084FF", fill_type="solid")
            header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            
            border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            
            # 헤더 행
            headers = ['번호', '신문사', '제목', '링크', '페이지']
            for col_num, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col_num)
                cell.value = header
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = border
            
            # 데이터 행
            for row_num, article in enumerate(self.articles, 2):
                ws.cell(row=row_num, column=1).value = row_num - 1
                ws.cell(row=row_num, column=2).value = article['press']
                ws.cell(row=row_num, column=3).value = article['title']
                ws.cell(row=row_num, column=4).value = article['link']
                ws.cell(row=row_num, column=5).value = article['page']
                
                for col in range(1, 6):
                    cell = ws.cell(row=row_num, column=col)
                    cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
                    cell.border = border
            
            # 열 너비 조정
            ws.column_dimensions['A'].width = 8
            ws.column_dimensions['B'].width = 15
            ws.column_dimensions['C'].width = 70
            ws.column_dimensions['D'].width = 50
            ws.column_dimensions['E'].width = 8
            
            # 행 높이 조정
            ws.row_dimensions[1].height = 25
            for row_num in range(2, len(self.articles) + 2):
                ws.row_dimensions[row_num].height = 40
            
            # 파일 저장
            filename = 'naver_news_results.xlsx'
            wb.save(filename)
            
            QMessageBox.information(self, '성공', f'결과가 "{filename}"에 저장되었습니다.\n\n총 {len(self.articles)}개의 기사가 저장되었습니다.')
        
        except Exception as e:
            QMessageBox.critical(self, '오류', f'엑셀 저장 중 오류 발생: {str(e)}')
    
    def clear_all(self):
        """모든 내용 초기화"""
        self.result_table.setRowCount(0)
        self.log_text.clear()
        self.articles = []
        self.input_query.clear()
        self.input_query.setText('주식')
        self.spinbox_pages.setValue(1)


def main():
    app = QApplication(sys.argv)
    window = NaverCrawlerApp()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
