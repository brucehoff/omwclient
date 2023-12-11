import time
import zigbee
from socket import *
from select import *
import sys

def encodebinary(x):
	ans = ''
	for i in range(0,len(x)):
		if (i>0): ans += '.'
		high = ord(x[i]) >> 4
		ans += hexchar(high)
		low = ord(x[i]) & 15
		ans += hexchar(low)
	return ans

def hexchar(x):
	if (x<10): return chr(x+ord('0'))
	return chr(x-10+ord('A'))



def run(minutes):
	starttime = time.clock()
	sd = socket(AF_ZIGBEE, SOCK_DGRAM, ZBS_PROT_TRANSPORT)
	sd.bind(("", 0xe8, 0, 0))
	sd.setblocking(0)
	listentime = minutes*60
	while (time.clock()<starttime+listentime) :
		# listen for 10 sec
		readylist = select([sd], [], [], 10)
		if (len(readylist[0])>0) :
			nodemessage, nodeid = sd.recvfrom(72)
			print "node: "+nodeid[0]+" message: "+encodebinary(nodemessage)
			#time.sleep(5)

	sd.close()
