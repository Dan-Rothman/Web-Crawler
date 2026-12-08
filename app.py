import time
import msvcrt
from bs4 import BeautifulSoup
from bs4.element import Tag
from collections import deque
from typing import List
import sys, logging
from rich.console import Console
from pathlib import PurePosixPath, Path
from urllib.parse import urlsplit
from datetime import datetime

from config import config
from data_aggregator import data_aggregator
from data_types import site_info, link_info, image_info
from request_central import request_info
from utils import url_utils
import request_central

visited: set = set()
checked: set = set()
configInst: config
dataAgg: data_aggregator
bfs_queue = deque()
counter: int


def link_bfs():
    """Takes the raw html from fetch_page, and burrows down to visit all the internal links
    that are navigatable from the given html. Maintains a queue that represents the path that was taken
    to get to the current link"""
    """print(url)
    print(len(visited))
    print(queue)
    input("Press Enter to continue...")"""

    """
    url is the full url of the site
    path is a list of urls in order of what you'd have to click on to get to the current url, not including the current url
    visited is a set of urls that have been processed by link_bfs. All should appear in site list
    raw_html is a string representing all of the html recieved from fetching the current url
    status_code is what status code we got from fetching that page
    """
    url, path = bfs_queue.popleft()
    if(len(bfs_queue) > 0):
        next_url, _ = bfs_queue[0]
        logger.debug("New head of the queue is %s", next_url)
    path.append(url)
    visited.add(url)
    raw_html, request = request_central.fetch_page(url, configInst.home)
    if request:
        dataAgg.request_list.append(request)
    site = site_info(request, raw_html, url, path, configInst.search_words)
    dataAgg.site_list.append(site)
    if(site.type == "Post"):
        logger.debug("%s is being added to Posts", site.url)
        dataAgg.posts_by_url[site.url] = site
    if request is None:
        logger.debug("%s did not create a request", site.url)
        return
    if request.status_codes[-1] != 200:
        logger.debug("%s errored out with status code %s", url, request.status_codes[-1])
        return
    soup = BeautifulSoup(raw_html, "html.parser")
    for img in soup.find_all('img'):
        if image_info.should_i_collect_image(img, configInst.home, url):
            img = image_info(img, path, soup, configInst, None)
            dataAgg.image_list.append(img)
            dataAgg.request_list.append(img.requestInfo)
    for link in soup.find_all('a'):
        toBeCollected = link_info.should_i_collect_link(link, url, configInst.home)
        href = link.get("href")
        if not href:
            if toBeCollected:
                dataAgg.link_list.append(link_info(link, path, None, configInst))
            continue
        href = url_utils.normalize_url(href, configInst.home)
        toBeCrawled = should_i_crawl(href, link, path)
        if toBeCrawled:
            bfs_queue.append((url_utils.normalize_url(href, configInst.home), path[:]))
            visited.add(href)
        if(toBeCollected and not toBeCrawled and url_utils.not_seen(href, checked, visited, bfs_queue, configInst.home)):
            raw_html, linkRequest = request_central.fetch_page(href, configInst.home)
            if linkRequest:
                dataAgg.request_list.append(linkRequest)
            dataAgg.link_list.append(link_info(link, path, linkRequest, configInst))
            checked.add(href)
        elif(toBeCollected):
            dataAgg.link_list.append(link_info(link, path, None, configInst))

def should_i_crawl(href:str, link: Tag, path:List) -> bool:
    #Check depth of crawl
    href = url_utils.normalize_url(href, configInst.home)
    if(len(path) >= configInst.depth):
        logger.debug("%s should not be crawled because it is too deep", href)
        return False
    #Weed out duplicate urls so there is no repeat visits
    if(href in visited or href in bfs_queue):
        logger.debug("%s should not be crawled because it has already been crawled or will be crawled", href)
        return False
    #Only internal links
    if(not (href.startswith(configInst.home) or href.startswith(tuple(configInst.otherHomes)))):
        logger.debug("%s should not be crawled because it is not an internal link", href)
        return False
    #Don't crawl excluded file types
    extension = PurePosixPath(urlsplit(href).path).suffix.lower()
    if(configInst.excluded_extentions and (extension in configInst.excluded_extentions)):
        logger.debug("%s should not be crawled because it has an excluded extention (%s)", href, extension)
        return False

    
    logger.debug("%s should be crawled, add it to the queue", href)
    return True
            

if __name__ == "__main__":

    output_dir = None
    resume = "resume" in sys.argv[1:]
    if resume:
        output_dir = Path(sys.argv[-1])
        if not output_dir.is_dir():
            raise SystemExit(f"Resume directory does not exist: {output_dir}")
        
    else:
        run_timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        output_dir = Path("output") / run_timestamp
        output_dir.mkdir(parents=True, exist_ok=True)

    
    loggingMode = "log" in sys.argv[1:]

    logFile = output_dir / "crawler.log"

    logging.basicConfig(
    filename=logFile if loggingMode else None,
    filemode="a" if resume else "w",  # Start a fresh log each run
    level=logging.DEBUG if loggingMode else logging.WARNING,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    datefmt="%H:%M:%S",
    )

    logger = logging.getLogger(__name__)
    if loggingMode:
        print("Starting log in %s" % logFile)

    configInst = config()
    dataAgg = data_aggregator(configInst)

    start = time.perf_counter()
    bfs_queue.append((configInst.home, []))
    console = Console()
    if resume:
        dataAgg.resume(output_dir)
    with console.status(status="Crawling site...", spinner="dots") as status:
        while(bfs_queue):
            if msvcrt.kbhit() and msvcrt.getwch().lower() == "p":
                status.update("Pausing this run")
                dataAgg.pause(output_dir, bfs_queue)
                print("Run paused")
                sys.exit()
            next_url, _ = bfs_queue[0]
            status.update(f"Checking {next_url}")
            link_bfs()

    dataAgg.create_files(output_dir)

    end = time.perf_counter()
    print(len(dataAgg.site_list))
    print(len(dataAgg.image_list))
    print(len(dataAgg.link_list))
    print(f"Runtime: {end - start:.2f} seconds")   
    print(f"Average Request Time: {sum(request.time for request in dataAgg.request_list if request.time is not None) / len(dataAgg.request_list):.2f} seconds")

