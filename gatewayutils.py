import httplib, urllib
import time
import zigbee
import sys
import digicli
import traceback
import os

freeMemoryPrompt = "Free Memory          : "

def getFreeMemory():
	success, response = digicli.digicli("info device")
	if (not success): raise RuntimeError("Failed to get device info.")
	# now get the 'free memory' portion of the command
	fmRow = response[17]
	i = fmRow.find(freeMemoryPrompt)
	if (i<0): raise RuntimeError("No 'free memory' report in device info:\n"+fmRow);
	j = fmRow.find("\r\n", i+len(freeMemoryPrompt))
	if (j>0):
		freeMemStr = fmRow[i+len(freeMemoryPrompt):j]
	else:
		freeMemStr = fmRow[i+len(freeMemoryPrompt):]
	freeMem = int(freeMemStr)
	return freeMem

# number of files
NUM_FILES = 10

# free memory margin, in bytes
MIN_FREE_MEMORY = 100000

HOST_NAME = "omwatcher-hrd.appspot.com"

def genLogfileName(prefix, i, suffix):
	return "WEB/python/"+prefix+"_"+str(i)+suffix

def logToFile(filename, message):
	if (filename==None): return
	dot = filename.find(".")
	if (dot>=0):
		fileprefix = filename[:dot]
		filesuffix = filename[dot:]
	else:
		fileprefix = filename
		filesuffix = ""
	day = int(time.time()/60/60/24)
	freeMemory = 0
	for i in range(1,NUM_FILES):
		try: 
			os.remove(genLogfileName(fileprefix,(day+i)%NUM_FILES, filesuffix))
		except Exception:
			pass
		freeMemory = getFreeMemory()
		if (freeMemory>=MIN_FREE_MEMORY):
			break
	if (freeMemory<MIN_FREE_MEMORY):
		# no room to write
		return
	# write to log
	logToFileIntern(genLogfileName(fileprefix, day%NUM_FILES, filesuffix), message)

def logToFileIntern(fname, text):
	if (fname==None): return
	#filename = "WEB/python/"+fname
	file = open(fname, "a")
	try:
		file.write("\n"+time.strftime("%a %d%b%Y %H:%M:%S")+"\n")
		file.write(text+"\n")
	finally:
		file.close()

def web_params(action, values, logFileName):
	params = urllib.urlencode(values)
	logToFile(logFileName, "Sending "+action+": "+str(params))
	headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
	conn = httplib.HTTPConnection(HOST_NAME)
	if ("GET"==action):
		conn.request(action, "/omwatcher?"+params)
	else:
		conn.request(action, "/omwatcher", params, headers)
	response = conn.getresponse()
	if (response.status!=200):
		raise RuntimeError("HTTPRequest failed for "+params+" \nReceived status="+str(response.status)+" reason="+response.reason)
	data = response.read()
	if (len(data)>0): logToFile(logFileName, "Data returned="+data)
	conn.close
	return data

def web_string(action, suffix, logFileName):
	logToFile(logFileName, "web_string: "+suffix)
	headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
	conn = httplib.HTTPConnection(HOST_NAME)
	if ("GET"==action):
		conn.request(action, "/"+suffix)
	else:
		conn.request(action, "/"+suffix, "", headers)
	response = conn.getresponse()
	if (response.status!=200):
		raise RuntimeError("HTTPRequest failed for "+suffix+" \nReceived status="+str(response.status)+" reason="+response.reason)
	data = response.read()
	if (len(data)>0): logToFile(logFileName, "Data returned="+data)
	conn.close
	return data

def webget(values, logFileName):
	return web_params("GET", values, logFileName)

# removes the leading '[' and trailing ']!'
def addr_extend_to_mac(s):
	return s[1:len(s)-2]

def getmyid():
	nodelist = zigbee.getnodelist()
	for node in nodelist:
		if (node.type=="coordinator"): return addr_extend_to_mac(node.addr_extended)
	return "UNK"


# yr.mo.day.hr.min.sec.0
def timestamp():
#	clk = time.clock()
#	millis = str(int(1000*clk)-1000*int(clk))
#	return time.strftime("%Y.%m.%d.%H.%M.%S.")+millis
	return time.strftime("%Y.%m.%d.%H.%M.%S.0")

# millis since Jan 1, 1970, in GMT (i.e. time zone independent)
def getrealtime(logFileName):
	return long(webget({'action':'gettime'}, logFileName))

# input: millis since Jan 1, 1970, in GMT
# following http://www.digi.com/wiki/developer/index.php/Read_and_write_the_Realtime_clock
def setclock(realtime):
	secsSinceEpoch = realtime/1000
        timtup = time.localtime(secsSinceEpoch)
	# need string that looks like this: "set time date=02.29.08 time=15:23:56"
        # yr4, mon, day, hr, min, sec, wekdy
        st = 'set time date=%02d.%02d.%02d ' % (timtup[1],timtup[2],(timtup[0]%100))
        st += 'time=%02d:%02d:%02d' % (timtup[3],timtup[4],timtup[5])
	success, response = digicli.digicli(st)
	if (not success): raise RuntimeError("Failed to set internal clock.")


