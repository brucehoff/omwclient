
import gatewayutils
import traceback
import time
import digicli

import sys
import imp

def run():

	# set the name of the module
	module_name = 'gateway_app'

	# 30 days, in seconds
	logtime = 30*24*60*60

	# if something goes wrong, sleep this many seconds before trying again
	exceptiondelaysecs = 5*60

	logFileName = "corelog.txt"
	nullableFileName = logFileName
	myid = None
	try:
		current_version = None
		gateway_app = None
		myid = gatewayutils.getmyid()
		realtime = gatewayutils.getrealtime(None)
		gatewayutils.setclock(realtime)
		startuptime = time.clock()
		
		while True:
			realtime = gatewayutils.getrealtime(nullableFileName)
			gatewayutils.setclock(realtime)
			#keep on logging. we will use a rotating file buffer approach to limit log file size
			#if ((time.clock()-startuptime) > logtime): nullableFileName = None

			# what app' version should I run?
			new_version = gatewayutils.webget({'action':'gatewayApp', 'gatewayAppAction':'version', 'senderid':myid}, nullableFileName)
			new_version = new_version.strip()
			# request new_version, given gatway ID
			if (current_version == None or current_version != new_version):
				# get gatewayApp_<version>.txt
				gateway_app = gatewayutils.web_string("GET", "gatewayApp_"+new_version+".txt", None)
				gateway_app = gateway_app.replace('\r\n', '\n')
				current_version = new_version

			# http://blog.edwardhuynh.com/2009/08/dynamically-executing-or-importing.html
			# reuse the same module if it is already there. See PEP 302 for explanation
			if module_name in sys.modules:
				module = sys.modules[module_name]
			else:
				# create a new module
				module = imp.new_module(module_name)
				# add the module to the sys.modules
				sys.modules[module_name] = module
				# stuff you have to set for modules see PEP 302
				#module.__file__ = "<{0}>".format(self.__class__.__name__)
				#"<%(classname)s>" % {'classname':self.__class__.__name__}
				#module.__loader = self 
				# pass some info in, e.g. the start up time
				module.__dict__['startuptime']=startuptime


			# execute module's code in the module's global name space
			exec gateway_app in module.__dict__

	except Exception, inst:
		try:
			gatewayutils.web_params("POST", {'action':'status', 'type':'exception', 'senderid':myid, 'timestamp':gatewayutils.timestamp(), 'message':str(inst)}, logFileName)
		except Exception, e2:	
			pass  # drop through
		gatewayutils.logToFile(logFileName, traceback.format_exc())
		time.sleep(exceptiondelaysecs)
		digicli.digicli("boot action=reset")