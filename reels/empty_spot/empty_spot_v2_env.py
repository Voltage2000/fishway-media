"""Autumn leaf palette for the Humber world (runtime only; tools/humber.py unchanged). Import BEFORE the world is built."""
import humber as Hm
AUTUMN = {"oak": [(70, 38, 22), (112, 60, 28), (152, 92, 40), (196, 132, 64)],
          "maple": [(84, 26, 18), (140, 44, 24), (192, 76, 34), (232, 122, 54)],
          "ash": [(92, 70, 24), (146, 112, 34), (196, 158, 52), (232, 204, 96)],
          "cottonwood": [(70, 66, 26), (112, 104, 38), (160, 146, 58), (206, 190, 96)],
          "silvermaple": [(96, 44, 26), (156, 76, 34), (206, 116, 48), (238, 164, 84)],
          "basswood": [(88, 76, 28), (138, 118, 40), (186, 160, 58), (226, 200, 104)],
          "birch": [(104, 84, 20), (162, 130, 30), (212, 178, 50), (244, 216, 104)]}
Hm.PAL.update(AUTUMN)
