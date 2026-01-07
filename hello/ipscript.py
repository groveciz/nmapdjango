from ast import arguments
from re import L
import nmap
import sys
import json

def nmapthis(ip):
    nm = nmap.PortScanner()
    nm.scan(hosts=ip,arguments='-Pn -sV -p 21,22,23,25,53,80,110,111,135,139,143,443,445,993,995,1723,3306,3389,5900,8080,81,82,8081')
    portDesc=[]
    portlar=""
    portlist=nm[ip]['tcp'].keys()
    for i in portlist:
        if nm[ip]['tcp'][i]['state'] == "open":
            portDesc.append(str(i)+" - "+nm[ip]['tcp'][i]['name']+" "+nm[ip]['tcp'][i]['product']+" "+nm[ip]['tcp'][i]['version'])
    if portDesc:
        for element in portDesc:
            if element != portDesc[-1]:
                portlar += element+", "
            else:
                portlar += element
    else:
        portlar="null"
    return portlar


""" argumentList =sys.argv
f = open(sys.argv[1],"r")
flist=open("portlist.txt","a")
lines=[line.rstrip('\n') for line in f]
nm = nmap.PortScanner()
portList=[]
portDesc=[]
lst = []
str1=""
for line in lines:
    if line == 'null':
        continue
    nm.scan(hosts=line, arguments='-Pn -sV -p 21,22,23,25,53,80,110,111,135,139,143,443,445,993,995,1723,3306,3389,5900,8080,81,82,8081')
    portList=nm[line]['tcp'].keys()
    for i in portList:
        if nm[line]['tcp'][i]['state'] == "open":
            portDesc.append(str(i)+" - "+nm[line]['tcp'][i]['name']+" "+nm[line]['tcp'][i]['product']+" "+nm[line]['tcp'][i]['version'])
    if portDesc:
        for element in portDesc:
            if element != portDesc[-1]:
                str1 += element+", "
            else:
                str1 += element
    else:
        str1="null"

        
    dicty = {"IP":line,"Ports":str1}
    print(str1)
    str1=""
    lst.append(dicty)
    portDesc.clear()
jsonStr=json.dumps(lst)
flist.write("\n")
flist.write(jsonStr)
print(jsonStr)
f.close() """