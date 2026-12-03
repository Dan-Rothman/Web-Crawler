import logging
import requests
from requests import Response
import time
from utils import url_utils
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

logger = logging.getLogger(__name__)
request_index: int = 1
request_gater: dict[str, int] = {}
robots_txt: dict[str, str] = {}
robots_dict: dict[str, RobotFileParser] = {}


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:161.0) Gecko/20100101 Firefox/161.0"
    ),
    "Accept": (
        'text/html,'
        'application/xhtml+xml,application/xml;q=0.9,'
        'image/avif,'
        'image/webp,'
        '*/*;q=0.8'
    ),
    'Accept-Language': (
        'en-US,en;q=0.9'
    ),
    'Accept-Encoding': (
        "gzip, deflate, br, zstd"
    ),
    'Connection': (
        "keep-alive"
    ),
    'Priority': (
        "u=0, i"
    ),
    'Sec-Fetch-Dest': (
        "document"
    ),
    'Sec-Fetch-Mode': (
        "navigate"
    ),
    'Sec-Fetch-Site': (
        "none"
    ),
    'Sec-Fetch-User': (
        "?1"
    ),
    'Upgrade-Insecure-Requests': (
        "1"
    )
}

class request_info:
    status_codes: list[int] = []
    time: int
    file_size: int
    urls: list[str]
    content: str

    def __init__(self, status_codes:list[int] = None, time:int = None, file_size:int = None, urls:list[str] = None, responses:list[Response] = None, content:str = None):
        if responses:
            self.status_codes = [hop.status_code for hop in responses]
            self.urls = [hop.url for hop in responses]
        else:
            self.status_codes = status_codes
            self.urls = urls
        
        self.time = time
        self.file_size = file_size
        self.content = content


    def row_headers(self) -> list[str]:
        return [
            "URL",
            "Time Elapsed",
            "File Size (kb)",
            "Status Code",
            "Content (if small)"
        ]

    def rowify(self)->list[str]:
        return [
            ",".join(self.urls) if self.urls is not None else None,
            self.time,
            self.file_size,
            ",".join(str(code) for code in self.status_codes) if self.status_codes is not None else None,
            self.content 
        ]
def gate_request(url: str) -> None:
    curTime = time.perf_counter()
    host = urlsplit(url).hostname.replace("www.", "")
    logger.debug("The hostname of %s is %s", url, host)
    if host is None:
        logger.debug("No hostname found in %s, will wait the full second", url)
        time.sleep(1)
        return
    last_request = request_gater.get(host, 0)
    elapsed = curTime-last_request
    logger.debug("Waiting for 1-%f seconds", elapsed)
    time.sleep(max(0.0, 1.0-elapsed))
    request_gater[host] = time.perf_counter()
    return

def robots_dot_txt(url: str) -> bool:
    host = urlsplit(url).hostname.replace("www.", "")
    parser = robots_dict.get(host, None)
    if(parser is None):
        current_robots = robots_txt.get(host, None)
        if current_robots == "No File":
            logger.debug("%s already confirmed no robots.txt", host)
            return False
        if current_robots is None:
            parts = urlsplit(url)
            robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
            content, _ = fetch_page(robots_url, None, True)
            current_robots = content
            if current_robots is None:
                logger.debug("%s does not have a robots.txt", host)
                robots_txt[host] = "No File"
                return False
            robots_txt[host] = content
        parser = RobotFileParser()
        parser.parse(current_robots.splitlines())
        robots_dict[host] = parser
    if parser.can_fetch("Crawler", url):
        logger.debug("%s has allowed us to crawl %s with robots.txt", host, url)
        return True
    else:
        logger.debug("%s has forbid us to crawl %s with robots.txt", host, url)
        return False



def get_file_size_kb(url: str, home: str, requestHead: Response) -> tuple[int, str|None] | str | None:
    if(url):
        logger.debug("Getting file size of %s", url)
        url = url_utils.normalize_url(url, home)
        if url.startswith("mailto") or url.startswith("tel"):
            logger.debug("%s should not be requested", url)
            return None
    try:
        response: Response
        if(requestHead is None):
            if(robots_dot_txt(url)):
                gate_request(url)
                response = requests.head(
                    url,
                    headers=HEADERS,
                    allow_redirects=True,
                    timeout=10
                )
            else:
                logger.debug("%s is restricted by robots.txt", url)
                return None
        else:
            logger.debug("Getting file size of %s", requestHead.url)
            response = requestHead


        content_length = response.headers.get("Content-Length")
        if response.status_code > 299:
            logger.debug("Error log? %s", response.text)
            return None

        if content_length:
            kbs = int(round(int(content_length) / 1024))
            logger.debug("Got a content length of %s which will evaluate to %d kbs", content_length, kbs)
            if kbs < 3:
                content = (response.text)
                logger.debug("This content was very small! %s", content)
                return kbs, content
            return kbs

        logger.debug("No size found, returning none. Request head: %s", response)

    except (requests.RequestException, TypeError, ValueError):
        logger.exception("%s raised an exception", url)
        pass

    return None

def fetch_page(url: str, home:str = None, robots:bool = False) -> tuple[str, request_info]:
    """
    Download a page and return its raw HTML as text.
    We send a User-Agent header so we don't look like some empty default bot.
    We also raise if the request failed.
    """
    try:  
        if url.startswith("mailto") or url.startswith("tel"):
            logger.debug("%s should not be requested", url)
            return(None, None)
        if(robots or robots_dot_txt(url)):
            gate_request(url)
            start = time.perf_counter()
            response = requests.get(url, headers=HEADERS, timeout=10)
            end = time.perf_counter()
            diff = round(end - start, 2)
            responses = [*response.history, response]
            maybefilesize = get_file_size_kb(None, None, response)
            if isinstance(maybefilesize, tuple):
                size, content = maybefilesize
            elif isinstance(maybefilesize, str):
                size = maybefilesize
                content = None
            else:
                size = None
                content = None
            request = request_info(responses=responses, file_size=size, time=diff, content=content)
            return (response.text, request)
        else:
            logger.debug("%s is restricted by robots.txt", url)
            request = request_info(urls=[url], content = "Restricted by robots.txt", status_codes=[80085])
            return ("Restricted by robots.txt", request)

    except Exception as e:
        logger.exception("Error requesting %s", url)
        return (request_info(status_codes=[9999], urls=[url]), None)