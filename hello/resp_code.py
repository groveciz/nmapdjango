import concurrent.futures
import requests

def statusChecker(url):
    headers={'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/47.0.2526.111 Safari/537.36'}
    try:
        resp=requests.get(url,headers=headers,allow_redirects=False)
        print(url+","+str(resp.status_code))
    except Exception as e:
        print(url+','+'"exception',str(e)+'"')
        pass


with open('https.txt' ,'r') as infile:
    lines = []
    for line in infile:
        lines.append(line)
        lines=[line.rstrip() for line in lines]
        if len(lines) >= 100:
            with concurrent.futures.ThreadPoolExecutor(max_workers=100) as executor: # optimally defined number of threads
                res = [executor.submit(statusChecker, line) for line in lines]
                concurrent.futures.wait(res)
                for fut in res:
                    if fut.result()==None:
                        pass
                    else:
                        print(fut.result())
            lines=[]
    if len(lines)>0:
        with concurrent.futures.ThreadPoolExecutor(max_workers=100) as executor: # optimally defined number of threads
                res = [executor.submit(statusChecker, line) for line in lines]
                concurrent.futures.wait(res)
                for fut in res:
                    if fut.result()==None:
                        pass
                    else:
                        print(fut.result())
