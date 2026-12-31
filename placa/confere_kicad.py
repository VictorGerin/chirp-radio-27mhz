"""Confere a placa: ligacoes, DRC e um SVG. Rodar com o python do KiCad 6:
   "C:/Program Files/KiCad/6.0/bin/python.exe" confere_kicad.py kicad/radio27.kicad_pcb PASTA_DE_SAIDA"""
import sys,os,faulthandler; faulthandler.enable()
import pcbnew as k
arq,o=map(os.path.abspath,sys.argv[1:]); p=lambda *a:print(*a,flush=True)
b=k.LoadBoard(arq); p("carregou",len(b.GetFootprints()),"pecas",len(b.GetTracks()),"trilhas")
b.BuildConnectivity(); p("faltando",b.GetConnectivity().GetUnconnectedCount())
pc=k.PLOT_CONTROLLER(b); q=pc.GetPlotOptions(); q.SetOutputDirectory(o); q.SetPlotFrameRef(False); pc.SetColorMode(True)
pc.OpenPlotfile("vista",k.PLOT_FORMAT_SVG,"vista")
for c in (k.B_Cu,k.F_SilkS,k.Dwgs_User,k.Edge_Cuts): pc.SetLayer(c); pc.PlotLayer()
pc.ClosePlot(); p("desenhou")
p("drc",k.WriteDRCReport(b,os.path.join(o,"drc.txt"),k.EDA_UNITS_MILLIMETRES,True))
