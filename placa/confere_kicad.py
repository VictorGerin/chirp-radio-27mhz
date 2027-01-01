"""Confere a placa do KiCad: ligacoes que faltam, DRC e um SVG. Rodar com o python do KiCad 6:

   "C:/Program Files/KiCad/6.0/bin/python.exe" confere_kicad.py kicad/radio27.kicad_pcb PASTA_DE_SAIDA
"""

import faulthandler
import os
import sys

import pcbnew as k

CAMADAS = (k.B_Cu, k.F_SilkS, k.Dwgs_User, k.Edge_Cuts)


def desenha(placa, saida):
    controle = k.PLOT_CONTROLLER(placa)
    opcoes = controle.GetPlotOptions()
    opcoes.SetOutputDirectory(saida)
    opcoes.SetPlotFrameRef(False)
    controle.SetColorMode(True)
    controle.OpenPlotfile("vista", k.PLOT_FORMAT_SVG, "vista")
    for camada in CAMADAS:
        controle.SetLayer(camada)
        controle.PlotLayer()
    controle.ClosePlot()


if __name__ == "__main__":
    faulthandler.enable()  # o pcbnew as vezes cai sem dizer onde
    arquivo, saida = map(os.path.abspath, sys.argv[1:])
    placa = k.LoadBoard(arquivo)
    print(len(placa.GetFootprints()), "pecas,", len(placa.GetTracks()), "trilhas", flush=True)
    placa.BuildConnectivity()
    print("ligacoes faltando:", placa.GetConnectivity().GetUnconnectedCount(), flush=True)
    desenha(placa, saida)
    relatorio = os.path.join(saida, "drc.txt")
    k.WriteDRCReport(placa, relatorio, k.EDA_UNITS_MILLIMETRES, True)
    print("DRC em", relatorio, flush=True)
