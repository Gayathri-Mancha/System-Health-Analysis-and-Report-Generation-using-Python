import OpenOPC
import pywintypes

pywintypes.datetime = pywintypes.TimeType

opc = OpenOPC.client()
opc.connect('OPCServer.WinCC.1')

tag = 'VM3_XV001_R3_DI_M_ON'
value = opc.read(tag)
print(f"{tag}: {value}")