Tags from every post:
    Tags should only exist on posts, you only need to pull them for posts
    Tags, seperated by commas, per post. Align with the post that it accompanies
    How many times each tag appears? How many tags are there? How many tags per post?
    Be able to go through tags and remove misspellings, get a sense of if theres duplicate or near duplicates
    Get a sense of how many tags per post is common, to make a standard if we can.
Produce a visual site map
    How many different ways can you get to the same thing?
    How many places does the same thing exist?
Media content in media library has a purpose and is visible
    Find all images
    Intersection of images and media library, delete all unused media in media library


*Make a marker to determine whether a link in the link_list came from the main navigation menu* DONE
*mark 'name of image' as the last part of the image src* DONE
*mark date published as itemprop="datePublished" on posts in site_list time tag* DONE
Hero img is the direct child of the post DONE
Featured image is the one that shows up in searches DONE
add 'parent link' as a field in img DONE
put extension in separate field for every type DONE
add 'dashboard' as a link type, indicated by the url having 'tablaeu' in it DONE
add 'post name' as a field for site_list DONE
have header and footer only 'exist as navigable' on home page DONE

Request gating??? 1 second per??? DONE
Make guesses about page names (akin to postnames) DONE
Request external links and record response code (200, 404, etc) to find broken links DONE
Pause to require the user to press enter again to proceed with crawling

NEW
Use H1 to put titles on not-posts DONE
Find size of files and put in separate column DONE
Find tags for each post and put them in a separate column DONE
true or false, display text for meta description. Example:
------------
Meta Description:
500 in 500 is an initiative, launched in June 2024, to help people out of homelessness by making 500 affordable housing units available in Allegheny County in 500 days.
 URL: https://analytics.alleghenycounty.us/2026/02/17/the-500-in-500-initiative-progress-report/ DONE
 -----------
 Mark when html is hidden (within a hidden class div maybe?) DONE
 make relative urls not relative DONE
 explain headers
 set up status codes to actually get 301s, add redirect status code DONE
 Tag file with each tag followed by the number DONE
 Fix file sizes
 -----------
 Put request limiter on every request
 Have 403 requests go through the other requester.
 Have request inside image_info constructor send itself to the data aggregator DONE
Dockerize the application
Make a test suite for this application
Make it so you are able to pause and resume the crawl. 
Move output files to a separate directory
Find tags in script tag class = yoast-schema-graph

