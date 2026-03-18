import requests
from bs4 import BeautifulSoup
import time

def crawl_naver_news(query, num_pages=1):
    """
    네이버 검색에서 신문기사 제목을 크롤링합니다.
    
    Args:
        query (str): 검색어
        num_pages (int): 크롤링할 페이지 수
    """
    
    # User-Agent 설정 (네이버 서버가 봇 요청을 거부할 수 있음)
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    all_articles = []
    
    for page in range(1, num_pages + 1):
        try:
            # 네이버 검색 URL 구성 (뉴스탭)
            # start는 페이지번호 * 10 (한 페이지에 10개씩 표시)
            url = f"https://search.naver.com/search.naver?where=news&query={query}&start={page * 10 - 9}"
            
            print(f"페이지 {page} 크롤링 중: {url}")
            
            # 요청 보내기
            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = 'utf-8'
            
            # 상태 코드 확인
            if response.status_code != 200:
                print(f"페이지 {page} 로드 실패. 상태 코드: {response.status_code}")
                continue
            
            # BeautifulSoup으로 HTML 파싱
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 뉴스 아이템 컨테이너 찾기
            article_containers = soup.find_all('div', class_='n8_DDlCjHxLYRO50CY50')
            
            if not article_containers:
                print(f"페이지 {page}에서 기사를 찾을 수 없습니다.")
                continue
            
            # 찾은 기사 처리
            for container in article_containers:
                try:
                    # 제목 찾기 (headline1 클래스)
                    title_span = container.find('span', class_='sds-comps-text-type-headline1')
                    if not title_span:
                        continue
                    
                    title = title_span.get_text(strip=True)
                    
                    # 제목의 부모 <a> 태그에서 링크 추출
                    link_elem = title_span.find_parent('a')
                    link = link_elem.get('href', '') if link_elem else ''
                    
                    # 신문사 찾기
                    press_elem = container.find('span', class_='sds-comps-profile-info-title-text')
                    press = press_elem.get_text(strip=True) if press_elem else 'Unknown'
                    
                    if title:
                        all_articles.append({
                            'title': title,
                            'link': link,
                            'press': press,
                            'page': page
                        })
                        print(f"{len(all_articles)}. [{press}] {title}")
                
                except Exception as e:
                    print(f"기사 파싱 중 에러: {e}")
                    continue
            
            # 서버 부하 방지를 위해 요청 간 대기
            time.sleep(2)
            
        except requests.exceptions.RequestException as e:
            print(f"요청 에러 (페이지 {page}): {e}")
        except Exception as e:
            print(f"에러 (페이지 {page}): {e}")
    
    return all_articles


if __name__ == "__main__":
    # 검색어 (URL의 query 매개변수)
    search_query = "주식"
    
    # 크롤링 실행
    results = crawl_naver_news(search_query, num_pages=2)
    
    # 결과 저장
    print(f"\n총 {len(results)}개의 기사를 찾았습니다.")
    
    # 선택적: 결과를 파일에 저장
    with open('naver_news_results.txt', 'w', encoding='utf-8') as f:
        for idx, article in enumerate(results, 1):
            f.write(f"{idx}. [{article['press']}] {article['title']}\n")
            f.write(f"   링크: {article['link']}\n")
            f.write(f"   페이지: {article['page']}\n\n")
    
    print("결과가 'naver_news_results.txt'에 저장되었습니다.")
