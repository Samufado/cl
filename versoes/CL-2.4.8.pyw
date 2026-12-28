"""
CL — apaga as SUAS mensagens de uma DM do Discord.

Roda no seu PC. O token fica só na sua máquina e é enviado apenas para o Discord.
Aviso: automatizar conta de usuário é contra os Termos do Discord e pode dar ban.
Use por sua conta e risco.
"""

import base64
import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog
from tkinter import messagebox
import urllib.error
import urllib.parse
import urllib.request

API = "https://discord.com/api/v9"
DELETABLE_TYPES = {0, 19, 20, 23}  # mensagem normal, resposta, comando, menu de contexto

# ---------- cores ----------
BG = "#020203"          # espaço: preto
GLASS = "#111319"       # vidro dos cartões (misturado com o fundo)
GLASS_ALPHA = 0.38      # quanto o vidro cobre o que está atrás (0 = invisível, 1 = sólido)
GLASS_LINE = "#262a34"  # borda do vidro
INSET = "#08090c"       # painel sólido do registro
FIELD = "#14161c"       # campos, trilhos
LINE = "#262a34"        # bordas
TEXT = "#eceef3"
MUTED = "#8b909c"
FAINT = "#5b606c"
ACCENT = "#4f74ff"
ACCENT_HOVER = "#6f8cff"
ACCENT_DIM = "#24326b"
RED = "#f2555a"
RED_TINT = "#2a1015"
GREEN = "#3dd68c"
YELLOW = "#f5b544"

# fontes (ajustadas em init_fonts conforme o que existe no PC)
F_H2 = F_TITLE = F_BIG = F_VALUE = F_BODY = F_BODY_L = F_LABEL = F_SMALL = F_SMALL_B = F_BTN = F_MONO = None
SCALE = 1.0


def S(v):
    """Converte pixels de design (96 dpi) para pixels reais da tela."""
    return int(round(v * SCALE))


def init_fonts(root):
    global F_H2, F_TITLE, F_BIG, F_VALUE, F_BODY, F_BODY_L, F_LABEL, F_SMALL, F_SMALL_B, F_BTN, F_MONO
    fams = set(tkfont.families(root))

    def pick(*names):
        return next((n for n in names if n in fams), "Segoe UI")

    display = pick("Bahnschrift SemiBold", "Segoe UI Semibold")
    display_light = pick("Bahnschrift Light", "Segoe UI Light")
    body = pick("Segoe UI Variable Text", "Segoe UI")
    body_b = pick("Segoe UI Variable Text Semibold", "Segoe UI Semibold")
    mono = pick("Cascadia Mono", "Consolas")

    F_TITLE = (display, 24)
    F_H2 = (display, 15)
    F_BIG = (display_light, 40)
    F_VALUE = (display, 12)
    F_BODY = (body, 10)
    F_BODY_L = (body, 11)
    F_LABEL = (body_b, 10)
    F_SMALL = (body, 9)
    F_SMALL_B = (body_b, 9)
    F_BTN = (body_b, 11)
    F_MONO = (mono, 9)

# ícone da janela (lupinha), embutido para não precisar de arquivo extra
ICON_PNG = "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAZrElEQVR4nL1bCZQdVZn+7q1bVW/p16+7093ZSWQNaCAwhDAMKkFwxBl2My6IRFDODCqKiHpEBp2jZ9TjDDpuo4wM5zg4jEEZQWA4KGEJEIjBEBJICAlZO0l3en1bvaq69875b1W9rV9ng+Pt87q2W1X339diaD8YsIwDKyQd2Nnsqfls3yXMspZC6wWA7gOYPcW9kx816ZDFZxnAaC/6MbNPg9euMRbvm3t4dC7e1u6lrWYBGB+yON9UKBRXjg3uewDYs948btkyCytWKAD6EKszg95Ik5HNTlua7ey6SWt9YRj6qcD3EIY+tJLQWk9xe+tonEOLPRgC6NW0y6MZdNywHwFOc3iErBg55jrnsLgw1+a9bR6d8wb27X9MyvCO4T0vrGyFrd3qaFgAiOr5vv75/8osca1XKaBSnoCUgWbM0syMGiSHGK1z2iCgAQkRB7RQ2QCbcESyz1vmxvdzrkvFkr7gwvfoMAytNWvWo3vaNASBf9fe7Rs+D4yOA8ushLNbV2iAd133+HzP3PvD0H/HxNigUkpqIRzYtu37fjWNIxpHj4A6RzQCm3BBM4JqSDAiwxCG0mw54xKMs1y+hwuLbxgcGry8OvHK641IYPHK6CnKdZ3j8j1zV3qVwtxiYTiwLNvIOQPTjDOllLKOBgGMMXoZ05qgmRoBdSQ0snyy33KuiTPqXJAgATp5LiClDLK5vO06qV0TB4aWTkxs3JqIA4/uup30Q66zZ/aDMfChEE5NyWloppScEvhIH7QHnq5xboX0a5zX7o42T45+yX1a01rim5Pz0Tb5M/vJsVZm37IsuzQxFvpVb25nb8+DwLRcBDMIRRE7TOs/5j+hsXx0eCCwDPCHuUStYTuup5WywjCw65qcNc2JThP16tcaqZbc00zVujhMyQWNHJSITu25ze+SMgzy3X02tLx7787nPk7WwVzt6Og7N5PrfHrkwB7JGOeMsQDQhgO0Jl46+GCMkWZl9bntbjHndLziFgQk1xv0QCNrJ9o+UYJNLN6CqCY9E7+HR9bFcIZG2NXTK/bs3P5OhLtWmSupXMetXqWotVIGGMuyxrLZfNm2XZ/Y6DC4gB8c+GgordpcbMdpDexdmxP9ql4ZgV+NXhPP0SBWp3XGP+I4c0URWeBXK+Y+wpEMfca01Muv+/itnHOwbLb77Zlc14tjI/sSmSdKJpRtBXTSuSMxh24qU/D9Ske8vhqFmqhH9OQ8ZIwrpbSTcAFRsVqt4vO33IZtr2/Bb1b8EtnObmilJ7M/Y5BhCEvYZAKx4JSF6OjIYe0fV0MIW9u2wMmnLAwGBwfP4Ols/sowDB1S8QA3/MMY14ksMm5Jg0Yw2LZD+02LPZKhNSnduv6fYg64xX3LEpWIqjE1jDLl2LljG7xqGbnOHLSWEfUN1SPqR9wg0d3TBce2oFQIYVkQQgCKzCNY1fPU5s2bnVKpcCXrm3n8ykpp/LxKeUJxbsWuWEIYpoXtVPyqlyHKu2666vueM7VemII74o0i4FhkTJrQUOOAxmc0eoaxnAMIpY9f3PMbBGGAT157NTi3W5QfIJXCx65ZjiefeAJvvLGNrBCUlHBTkRsT+L5y0xnuuqknBNN6QRgG9LJJQBGgge/bQthjUoZdnld2m0WgDgD5CokGSqWzXtUrp8wJzhTpCJpmc4f2GQwCW13kRgQQ8Mki4mv0UxrpVAb79g2gXC4nE2pmUceI4JzhV/f+EqGUsIWIECkEKuWiEaWuri7Wme/CjFlzF7C+GccF42NDQkXs0YIBA4DPGfeklJ1g5lXx/0bvi0MId1xD5zm9zOAyQkoq0zHslYu9sbmsKiktpaRoHyPUjxNqJiaf8KuUNpQMgqq5JmwnQlCTvqr7H4nFiE0gzly8xCBv3ry3YdmHPoq77/p5SOihCKKNcouepTWcUEknvh5N4nWTZFk2LOEgCFXe96VZZANArFAu9kaHHLriu9FTWoAnMY9P1ZylGuS0UYb6XDBkMmnzTqJyKEOQ5YrMGz2DQI3eH6030rbE3DIIcezxxyOVTuGldWsxPj6Ggb37BeufeYIeHx2MzUh9ES0IqYd+MeCMC9hOCr6vUPWBWbPn4OSTT8KcOXPguqnI4DfJ9qGGsdGR8SKglI6CQeJ8KWFxhR07B7B69Wqj7CZGRuCmHQiLG0WX3Nv4viQuIOrbkVdv9un59MwZs+eBOKBJCVEAwS0rCAI/xTmXpAiVVGZeEnaS4rGdDIolHwtOPhXXX38NLrxwKWbP7ofrtBD4CAeB4Ma2gkjiS/NKOAxY9cLreOeS83HiO07CjZ+5AXfeeRdGR4Zgi0jJRTgg22/AN8BOm9aLnmm9GBraj8L4OBaetoSsmbEWi85YglgWE+/LMA0FLRYdpzOdJaPMWCJPdeBLnsbya6/H126/GX19WZRKQLmsUSyqowdeawjBsG37PuwZGMT8Y2Zh/txe7Nk3gj17dmLPwAiWXvQ+HDt/Lr56243424svxoc/+GEM7NkJIbgBOFGKZDK9Sglnn3MlrvjA1Xhp3Rr89jf3oFQcx4xZx+CkkxeZyF/U3MtY3uheKRUn0+FVKjmlKBAkPJFPIOC4HdoP7ernbvp06utfuwETE8D+/RKWlYStRxgwNgxizUyG4977nsSPf3Yfbvvyctz+hUuw4n9fxqeu/wouvvIC/P7hn2GiDBSKJHbzDFHIqEgZhcBkahlDoLUSTirNnnvmcWx5bSP8qofhA4MYGxvBG1tfwUsvPkOOWcwBxjbH3l/tn5FJCg1i02JFbF8O2RVXfsD96q03YGiIolziCot01OHGT1MOqYAgJI8xi67uXjhOGr4C8vkunLpkEfr6+vD8izvgeQquyzE6OgGvWkUmm0U6ZePA0H4tBGecWweqXrmXW8IeHh7C/oGdBlFuOotUOm0UdblcQO90owOsJg5oGjUzz8EtG1JZmDlrLr74pVtYoagRysjmqlp+5c0jQEpydjTCUEFphvESsPjM0/CHR/4dT6/aiIsvuw62UJB+CUoFKBaGke/swOdv+Sq+dtvNLAx8WJaYOX3WfEyMHUC5PI7TFl9gLNWLz/0WtpODRb4BFFKpLMWTJNvWQX7EJAJCpFCpSlxy2ZWYe0yPkXXyb2jBb+XPcIDroKsrC/LZwxDwvABDwyVMFErGzYUmcytRKo7iqmtuQv+MeTjhpLdj8VnnGOSddtZF+tobvoUF71gCGVYMkUhHnL7kIvTNmIMw8AhJGNy3FYLBil2BqfmXcwHNBDLZDrz7vPNRqWhDnbAN5U1S4miGuY1hoqDxwSsvwOUXv8v474HUWPXsWnznu/+GlEPxCIcMyRGSWLjoXFT9AGOjg/jE8g9AqxC24Fj73ANs7py5OOGkU/HHZx/G+hcfRzqTww03/wiP/98vMLBzMyjNp7VKlGBdB0wapPwsG0px9M+chblz56NcYYZdjdy30eJHNRJHCEA67SCbceCTUjf+v8LY6DAyKQ5GAZCKtP3fXPFpbNvyJwzt32VcXDqvdQjXTmH71vXYuX0ThG2DW4KSuvjpHTfC84qwbAdOKoN8Vz8EaXZGAUXbtFa0MDJ9oeTId/UazUmOT6uDQ7rSshhGx7yWFNnhc0SNe4wli8zZ+DjDiSeeiLvuuhPZbMaw9O5dA/jCTddhy6vP4RPXL8fll74Ht3z2Y9i+bRNZf+Ry3Th36eW4/94fGNNISrpSHMb048/Auy/4LB6+/yfwqqQr7EQJHkQEjKMk4DipqrDTQkq6YfLSmdK48+5Hsfr5deAsNGxKHhrJa93LrCc6Itc1jnYpdxcnNUzNwdQd4p+JURRcx8Jnb7oFF73/dNhOHqTsfN/D7NldmDmjC47jQoUBUpk09g1sw/PPPoq/vvR6/NedJt+JBae9F8eeuARcuOa4Uho1MQWbdey7dXFifIrEZkRo207JQHJ24oLT+Q9++KN44dFlpTUyaYYNrwzg9m/+FJkUEPoVKEkICAwACYD1LA+F2SIIfM8xaDGKLQZeS8gwMCzLyAFDpPCKxXFkM2ksOv1UFCfK2LzpJeRynZg/fz7CsIqN619AuTRm1kbI78j1IJPpwDHHLcbIgd3on3UKpNT403P/jcCvGDf+jHM+AEHscTARoLOWcEMF2KQrWhUf3VbxgO6eTsyc3oc9e3YB2ocMEgSQXNZTVfTHyHNhEAZgww11BCgZwnEs47ubokylDFsw5PN5zJt3LJ5d9SyltaBVgPGxA9iz63Uo5RuLwcgfUaGR+cLECMZG92N0ZL9xjra88rSBRtgpcIvmSWzZuJKUoA3GKaxsn5uLQkm4mnwmTlp5MosEVY2ufAdu/NRV2LDxtYhqBBQFNS35vYa0dpztaEhrKwnHAZ5Z9QzWvfg8zjr7XTjnnNOw5oX1+OMLTyGXyyOdTumeaXPZsg9dZ5Dzy7vvQLE4aqyCCr0Y4drYemNFAs+s0bZTRpwNMRpSjYKAmpoD4tCSwk9TQrCMXW4nJ6Uy0NffjffNWdJelJqntx2UlOvsBLZu3Y2RwYdw/Alvx0eXXwHNuvH4Yw/g+dVPquLEWKm7pzf3wasvw/gY8Kt7fmzc4Ep5DDqowE1njHfqVwrG1hPFo2gx0jXNsAGC/HzOySa2R0CU+7DjYEi0tf3J8MsKhcLklxzuoDUUCgwLT1uM5f/wBcw/dgF27PRRLlcN5eYeczz/y3PPywUB8L3v/ATVqmdSY7bj4v2XfBacMfzu/p+gWhnHiQvfi7HhnRgceIXil6Zwv3GIyAy2E4EYeBIDk3cjDhDGU2u/eMBxOFIpCk6OMiQ2CgxYdMbpWLzkdMNtlPRx3AyEncaVV30Vl11xKl57tYJrlp0WURYhdOjjI9feho6chUceuNPId9e0eTjjnA/h5TX34dWXHqWMVVskCCrzM94gFw0IiLIrsSdIKf02SjACXsO2Gd7YcQCbNm2pae5IuUUlquZcf2wGG15KkZxUEjNnzcHChRSqKuzevRujw7vltq1bw0y20/WqIf7w2AasW7MSqbSLVKrHeIPkf/z+kXtV1Stwo0TdDrzwxE/R1dOHnr55sSltpHF9HYJ8gEYE1LNBDZrCzDGomMQBifc3OFTEL+55ECPDg9DSi/0Av8EXiP0BU6+LtH6yiCgnE3mkZFY/cvUnccF7z8ba+1/Aff/zc96ZSwklNf7jBzfCYgx9M49F97Rj4JUO4Iabv4tcF7D80rP47jfWIJXpQeCXTOT6+99+u6b5iSDthiD2Ji8uwU5HR7ZQLJY6KMdaWyCZSsM9VhsEANwCRscqKBY9Ey/IwIIKBZSyW5wh1YSIxDTatutJGbiWsNn4+Dj27d2HalWjf8YxOPucC5gQzJJhCeMjezGwaxMu/cg/4+W1D+DJR/4Fzzz1exM8kc/gpLoM8fpnLkCpeADVylgkxAepbrFjF31Sl8ukJSOhtYUIwjC0644LiQAlGpiJuj7z+VuNzSWNnTAKaQvLAp56ei02bSJ3NISSPpQM2lA/QUSChHoViux1T08/Ll92NfL5jto7aJvJAhteegV3fONj6J8+1yi60ZEd8L0SVOhDUBEk9I2+uHz5T7D6Dz8y8cqiv7oWD9/z98ZZaox5iOPy3dPJClgmfZRwQCi1bZReIrOxy2pxC4VCASOjE+jr7UEQNiZOja+Ac//qTJx55hn1LG+TzLWmLCcPYv902kapWMHOnfsNN6VTaUipTCwiFceceacYyk6M7TdFFnKBtUVhuW8eHgQVPPabf0RhfC+ynTOw5eWH4ixR+zezE874tC5XkoxsmyXFrEFOhR+EuHTZtTjr7MUol5VBXLM4UPnq6DOilAl2XeDRhx/E6mcexYUXLcM7zzsPVAMxYqoAywYGB3bh+9+4HEF1wgRHMvQgA88ASZybxPuk/ExG2EnXzHyCiBoHMGILyvM3ICAxf8aaUTmLs6qmZC0XWP+nNVi4aHGUwFDt7NhRwx+lwgU3C87m8lFGaKIMr5IoSoZsLhNxX0M1iYDJdPSYiI8GeX0kYkxY5MYbBSiEqFAXTBgG2UZuEElKrJEBSG3QY4XFDigpc3RZKakcNyV37thqr3txHRb9xSKUSpSvP/ok6CQEgEOWgXec/i6cfta5eGntc7jzh/+kHdsmTy+cNfs46/KrPscJAVFBxZS74boZTJ+zAFs3rjQVYVK8tu2UlJIUbAWMsVR8QzPLIkGA4a+m84yMgNY6AwZLKU2pxkBYoqC17nnq8d/p7t6ZbMas6YY65IG9tcOB7URFDa9UCJVrs9LEECo9/cYK0S8Jl9PZbnilEWx79SkDfGLGwzAgn5hRqZ22YRgSEibpAnbSWV/Slao1hQ6IyxNxrw0NSxDFOXL5fpx/0TL0T5+JsEkhtowkudHuQsOm9Qo9ruqVTERIZyxLY2jvDqx69Hvo7JqBpRd/CU7Kxgsr78Kqh79lyl+RyT289HSDDuCxeZhyakN/IelEzQgJVa9Yfuyh+zIXvP/D6OntRRDEctlwW1KuMmmySfhJ5Lf9G2mksjlkqA9AAW4aKBYq2Lvr5UhYLAdPP/x9/PGpn06O8o5giFr2t3U0KQUV1+fJH6aw1bhJtrHRIOsQZXRrsNAsKmZazLipQ4MHjB2OnquaO74ausCaj2N3OfYdyNGplIblwjMvVbu2rbZ/9s1zUBjbDSeVjR93dMlYUW8yarnSUq6mKmy9Ysep2mpnuvNw0/mmHGHkOigTGFHebePax7BtMyUxvChLJKNkBiUv61uS5yR7RE5ZlEgxwY5JqgSxUxUQynngU2+AQiqTh5TVCKmHyfqTEcCS/tuDD5piFEzcdUXFyGyu1zQlBD5RiJypSBcIm2Ng93asf/4BjAxtA/WdRMAnWaLkVwc2QkTLNt43SKFskQp4dExEoOxR1CJTD26OfIio5nsoBNDDOahI2tBYio78DKORSQSMMNgcKpB49aUnsHXjEwiDsnGMyDvTMeVrCDCAx9SNj5FQ3AAfc4NKOCQCXGnT8xOEYSAiJ+2gwBM/HrSvWdTL44eA3zQlqrh8Tj24tpPpnAGvqk0Mb7scw4N7sXndQxjZvyX2CDVCyrxCV5XWbhICJw0N0c/EBsYVVUqyqOGB0mkJFyRhdUMgBa4Ph+qc84ol7GIY+N1aR32PkxGAw2hiqPU6EeU1U1JxJ5WDcLpNfZDUw44Nz2DH5icR+iWTPwjj/Byt0bbtggyDuHMgqkZHHnbULmRxETIOVZW+awoxMd2aY4l68db3q85kmjXdYIaUMsMYD6Iut/bIEk0QHsYgb1+FFZ7KTIPIpDE6PIjtGx/B6ODr1JNLwTH1Rk8Ii3Nf8g4C2KvK3loN0jQwRGKn49K8VKEdJS1I0ZBct7bhNbfUNOcrph6xQ5Sf0kdBxAFh0ifUBCg5/64oB0GYonAgbvsJ6FmhVna6czZ2b1mH7RsfMpqdqq9K+ow0t1SKmvji4IQqy9pXkkJM01wUeaSG0pH4RU1kDUCbOZPAadk/PKVHHS6tFI6CNrMbCjB9gHM2Q0pNCr1uyglaP8xENcv6/SSsQqT18MB6WS2PCkaNEZxqb6GxkHGQwgxQ5t2EAgSahYKqAQR0ncKNgLWxw0lP8Jsb7R6gGafcEg5wpvkmi7IZcTdo44/kM5t2RyzOyADTsa01o44xJYOiT96Y6csiatcWGlOz3ioHqXQ26tVq7AGcAgmtjVUHhf/okKO1Mh+BaIZNXEGvFJZRwpOZjlHVx88rcvcamhc1mKWURcFGTKGkmZG8yqS7O2Hrdss0/cBVS1jlZuDxZxhR+wuVxrQMV/IgsH+ttedz0+HYJjdsGqaS1TV0bdbWbeTZ9LQ5rthrdEoT4M3t8MlQSrlSqgiJf9ahNbUEC2H7lVLh13zrmi9vhJaPu67J8x2yxavW428AS6gcNVn7vuyPWkoO/oRo09DPd8hFv1WsQe08UqUzncS4j5dKoxuNLpTS+aawfPoc7BCqlR3quDmqesvzBG92EKNynUp3MK9Q/Cad4cuWLbNee/7Lq2RQvTubFUJpGMc2Zl2fcVb4MwnnQRfe9mzSIns4gwovMgjyXf1CyuDuYnFoFX0uxFes+JXC7bfzwZGZN2pZejWdErZSiFw4DUcrnXvT/W9v/dDkErupTNF1U6V2SGg8Z6pOoR925KbZXIhXhwd33gjcTl/Gmg8YNL4ODG/+RKHg2RcL5u1Kp4VQMuGElge/mVWbhKUoMUaKMur+TqfTJTeVqlBKfMqbJg9GXmMYVNNhGKRaPT3OuUqlMlRRNcdh6AcduWkilc7tmhjZczH1cIOARi1J+HVFX1DtWvvFrWMlfb7FvQ0dOds28YlqzPO2prEmF1QPdkzLDIIgq7U2ipK8sUqlkvU8L23yikeIXfqUr923jOSWhKEvpCL3Tquunll2Kp3bMD6y6/xqtboV0HSPUfj1OHjFCklI2P2nr7w+sIedq1X5ro6s5um0TcadLAT5itQYdvikOhhAk5DYuj3SYfSByV7L0Defznbkeqye3jncYvyuwb2vn1utVl9v+DzYjDbajWTj6wY7x5317aWuq2+CUheCOalAkiKhVpaGDIzxoOLEaS2BKhtC2iTb0/DTlAPwoSUdUwE1zhLRtja3OTmSlNjq5bWkuSquX8aJGvOZr+PS1mOMPVaaGLujVBo+7I+nEWOTLVv2d3wFcQWAty353qkpUbkETC1lWi3QWvdR71Qtvm9sgIoXaM7F2Zt6XN+c9UGS+jLJkARRDQAn3WJEsIaCaq203oAARNZrCIxtIg9vvDT0QFAqRZ/PRx+Htv18/v8BLt5RHMsL2+QAAAAASUVORK5CYII="


# ---------- Discord ----------
class DiscordError(Exception):
    pass


def request(method, path, token, data=None, insistir=True):
    while True:
        req = urllib.request.Request(
            API + path,
            method=method,
            data=json.dumps(data).encode() if data is not None else None,
            headers={
                "Authorization": token,
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read()
                return json.loads(body) if body else None
        except urllib.error.HTTPError as e:
            if e.code == 429:
                if not insistir:
                    raise DiscordError("O Discord pediu calma, então parei por aqui.")
                try:
                    wait = float(json.loads(e.read()).get("retry_after", 5))
                except Exception:
                    wait = 5
                yield_wait(wait)
                continue
            if e.code == 401:
                raise DiscordError("Token inválido.")
            if e.code == 403:
                raise DiscordError("Sem acesso a essa conversa.")
            if e.code == 404:
                raise DiscordError("Conversa ou mensagem não encontrada.")
            raise DiscordError(f"Erro do Discord ({e.code}).")
        except urllib.error.URLError:
            raise DiscordError("Sem conexão com a internet.")


_rate_listener = None


def yield_wait(seconds):
    if _rate_listener:
        _rate_listener(seconds)
    time.sleep(seconds + 0.5)


# ---------- worker ----------
# ---------- versão e atualização automática ----------
APP_VERSION = "2.4.8"
# onde ficam as versões novas (repositório público no GitHub). Vazio = não procura atualização.
UPDATE_BASE = "https://raw.githubusercontent.com/Samufado/cl/main/"
# de onde vem a versão nova, igual nos 3 apps (Mira, Otimizador, CL): o site, sem cache. O versao.json do GitHub
# fica até 5 min em cache (e o "?t=" não fura). Se o site cair, lê do GitHub.
VERSAO_SITE = "https://samufado.painel-staff.workers.dev/api/apps/cl/versao"


def ver_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:3])


def _fetch(url, timeout=8):
    sep = "&" if "?" in url else "?"
    req = urllib.request.Request(f"{url}{sep}t={int(time.time())}",   # fura o cache do GitHub
                                 headers={"User-Agent": "CL-atualizador", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def can_self_update():
    """Só se atualiza quando roda pelo pacote (Abrir CL.exe), nunca o código-fonte do projeto."""
    return bool(UPDATE_BASE) and getattr(sys, "_cl_pacote", False) and os.access(__file__, os.W_OK)


def install_update():
    """Procura versão nova. Se tiver, baixa, confere e troca o CL.pyw. Devolve as infos ou None."""
    try:
        info = json.loads(_fetch(VERSAO_SITE).decode("utf-8"))
    except Exception:
        info = json.loads(_fetch(UPDATE_BASE + "versao.json").decode("utf-8"))
    sha = str(info["sha256"]).lower()
    if ver_tuple(info["versao"]) <= ver_tuple(APP_VERSION):
        return None
    skip = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pular_versao.txt")
    if os.path.exists(skip) and open(skip, encoding="utf-8").read().strip().lower() == sha:
        return None                                 # essa versão já deu erro aqui antes
    # cada versão tem um arquivo com nome próprio: nunca vem do cache uma versão misturada com outra
    # o site manda "url" (link preso ao commit); o versao.json antigo manda "arquivo"
    url = info.get("url") or UPDATE_BASE + info.get("arquivo", "CL.pyw")
    if not url.startswith("https://"):
        raise ValueError("link de atualização inválido")
    data = _fetch(url, timeout=20)
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError("o arquivo baixado veio diferente do esperado")
    compile(data, "CL.pyw", "exec")              # não instala código quebrado
    me = os.path.abspath(__file__)
    shutil.copy2(me, me + ".anterior")           # guarda a versão atual, para voltar se der erro
    with open(me + ".novo", "wb") as f:
        f.write(data)
    os.replace(me + ".novo", me)
    return info


DAILY_SAFE = 1000  # acima disso por dia, o risco de trava cresce
# conversas com essas pessoas não podem ser limpas pelo CL
PROTECTED_USERS = {"740955991440490507"}
PROTECTED_TEXT = "Essa conversa é protegida: o CL não apaga mensagens nela."


def is_protected(channel):
    return any(str(r.get("id")) in PROTECTED_USERS for r in channel.get("recipients") or [])


# ---------- DMs fixadas ----------
CHANNEL_FLAG_PINNED = 1 << 1


def _pb_numbers(buf, out, depth=0):
    """Lê um protobuf cru e junta todos os números de 64 bits que aparecem (IDs ficam assim).
    Não precisa conhecer o formato: as configurações do Discord mudam de lugar com o tempo."""
    i, n = 0, len(buf)

    def varint():
        nonlocal i
        v = s = 0
        while True:
            b = buf[i]
            i += 1
            v |= (b & 0x7F) << s
            s += 7
            if b < 0x80:
                return v
            if s > 70:
                raise ValueError

    while i < n:
        key = varint()
        t = key & 7
        if t == 0:
            out.add(varint())
        elif t == 1:
            if i + 8 > n:
                raise ValueError
            out.add(int.from_bytes(buf[i:i + 8], "little"))
            i += 8
        elif t == 2:
            ln = varint()
            if i + ln > n:
                raise ValueError
            if depth < 8:
                try:      # pode ser uma mensagem dentro de outra… ou só um texto: se não ler, ignora
                    inner = set()
                    _pb_numbers(buf[i:i + ln], inner, depth + 1)
                    out |= inner
                except (ValueError, IndexError):
                    pass
            i += ln
        elif t == 5:
            i += 4
        else:
            raise ValueError


def pinned_dm_ids(token, dms):
    """Quais dessas DMs estão fixadas. Olha a marca de fixada do canal e as configurações sincronizadas
    da conta (favoritos/fixadas): qualquer DM citada lá conta como fixada. Na dúvida, fica aberta.
    Levanta DiscordError se não der pra ler as configurações."""
    ids = {c["id"] for c in dms if (c.get("flags") or 0) & CHANNEL_FLAG_PINNED}
    res = request("GET", "/users/@me/settings-proto/1", token) or {}
    nums = set()
    try:
        _pb_numbers(base64.b64decode(res.get("settings") or ""), nums)
    except (ValueError, IndexError):
        pass
    return ids | {c["id"] for c in dms if str(c["id"]).isdigit() and int(c["id"]) in nums}


class Closer(threading.Thread):
    """Fecha DMs e sai de grupos (o mesmo pedido do Discord: DELETE no canal). Não apaga mensagens."""

    def __init__(self, token, items, events):
        super().__init__(daemon=True)
        import random
        self.rnd = random.Random()
        self.token, self.items, self.events = token, items, events
        self.stop_flag = threading.Event()

    def run(self):
        global _rate_listener
        _rate_listener = lambda s: self.events.put(("log", {"text": f"Discord pediu calma, esperando {s:.0f}s…",
                                                             "color": YELLOW}))
        done = failed = 0
        next_break = self.rnd.randint(20, 35)
        for it in self.items:
            if self.stop_flag.is_set():
                break
            try:
                request("DELETE", f"/channels/{it['id']}", self.token)
                done += 1
                self.events.put(("closed", {"id": it["id"], "ok": True}))
            except DiscordError as e:
                failed += 1
                self.events.put(("closed", {"id": it["id"], "ok": False, "text": str(e)}))
            end = time.time() + self.rnd.uniform(0.9, 2.0)
            if done and done >= next_break:   # respiro de vez em quando, como na limpeza
                end += self.rnd.uniform(8, 20)
                next_break = done + self.rnd.randint(20, 35)
            while time.time() < end and not self.stop_flag.is_set():
                time.sleep(0.1)
        self.events.put(("close_done", {"done": done, "failed": failed, "stopped": self.stop_flag.is_set()}))
# ---------- mandar mensagem repetida (ideia do Theus) ----------
# Só pra amigo e uma pessoa por vez: é brincadeira, não ferramenta de spam. Era 10; o Samufado subiu pra 40 em 28/12/2026.
MANDAR_MAX = 40            # vezes por envio
MANDAR_DIA = 40            # mensagens por dia, somando todo mundo
MANDAR_ESPERA = 10 * 60    # segundos até poder mandar de novo pra mesma pessoa
MANDAR_TEXTO = 200         # letras por mensagem


class Mandados:
    """Quanto já foi mandado hoje e quando foi a última vez pra cada pessoa (vale mesmo fechando o app)."""

    @staticmethod
    def _arquivo():
        return os.path.join(APP_DIR, "mandadas.json")

    @classmethod
    def ler(cls):
        try:
            with open(cls._arquivo(), encoding="utf-8") as f:
                d = json.load(f)
            d = {"dia": str(d["dia"]), "n": int(d["n"]), "ultimo": {str(k): float(v) for k, v in d["ultimo"].items()}}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            d = {"dia": "", "n": 0, "ultimo": {}}
        if d["dia"] != time.strftime("%Y-%m-%d"):
            d["dia"], d["n"] = time.strftime("%Y-%m-%d"), 0
        return d

    @classmethod
    def anotar(cls, pessoa):
        d = cls.ler()
        agora = time.time()
        d["n"] += 1
        d["ultimo"] = {k: v for k, v in d["ultimo"].items() if agora - v < MANDAR_ESPERA}
        d["ultimo"][pessoa] = agora
        os.makedirs(APP_DIR, exist_ok=True)
        novo = cls._arquivo() + ".tmp"
        with open(novo, "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(novo, cls._arquivo())

    @classmethod
    def impede(cls, pessoa, vezes):
        """Por que não dá pra mandar agora ("" = pode)."""
        d = cls.ler()
        falta = MANDAR_ESPERA - (time.time() - d["ultimo"].get(pessoa, 0))
        if falta > 0:
            return f"Você acabou de mandar pra essa pessoa. Espere {int(falta // 60) + 1} min."
        if d["n"] + vezes > MANDAR_DIA:
            sobra = max(0, MANDAR_DIA - d["n"])
            return f"O limite é de {MANDAR_DIA} mensagens por dia. Hoje ainda dá pra mandar {sobra}."
        return ""


class Mandador(threading.Thread):
    """Manda a mesma mensagem algumas vezes pra um amigo. Qualquer erro para na hora, sem insistir."""

    INTERVALO = (2.0, 4.0)

    def __init__(self, token, pessoa, texto, vezes, events):
        super().__init__(daemon=True)
        self.token, self.pessoa, self.texto, self.events = token, pessoa, texto, events
        self.vezes = max(1, min(int(vezes), MANDAR_MAX))
        self.stop_flag = threading.Event()

    def run(self):
        import random
        n, erro = 0, ""
        try:
            for i in range(self.vezes):
                if i and self.stop_flag.wait(random.uniform(*self.INTERVALO)):
                    break
                if self.stop_flag.is_set():
                    break
                Mandados.anotar(self.pessoa["user"])      # antes de mandar: sem conseguir anotar, não manda
                request("POST", f"/channels/{self.pessoa['id']}/messages", self.token,
                        {"content": self.texto, "allowed_mentions": {"parse": []}}, insistir=False)
                n += 1
                self.events.put(("mandou", {"n": n}))
        except DiscordError as e:
            erro = str(e)
        except Exception as e:
            erro = f"Erro inesperado: {e}"
        self.events.put(("mandar_fim", {"n": n, "erro": erro, "parou": self.stop_flag.is_set()}))


DISCORD_EPOCH = 1420070400000  # ms; os IDs do Discord (snowflakes) carregam a data de criação


def snowflake_from_ms(ms):
    return max(0, int(ms) - DISCORD_EPOCH) << 22


def snowflake_ms(sf):
    return (int(sf) >> 22) + DISCORD_EPOCH


class SearchUnavailable(Exception):
    pass


TIPOS = {"": "Todas", "file": "Com arquivo", "link": "Com link"}


def filtro_txt(texto, tem):
    """O filtro em palavras, pro histórico e pra prévia ("" = sem filtro)."""
    p = [f"com \"{texto}\""] if texto else []
    if tem:
        p.append("só " + TIPOS[tem].lower())
    return ", ".join(p)


class Worker(threading.Thread):
    """Procura as suas mensagens, mostra a prévia, espera a confirmação e apaga das mais novas para as
    mais antigas.

    limit    — para depois de apagar essa quantidade (None = todas)
    until_ms — não apaga nada mais antigo que essa data (None = desde o começo)
    texto    — só as que têm esse trecho, sem ligar pra maiúscula ("" = qualquer uma)
    tem      — "file" só com arquivo, "link" só com link ("" = qualquer uma)
    """

    def __init__(self, token, channel_id, delay, events, limit=None, until_ms=None, texto="", tem=""):
        super().__init__(daemon=True)
        import random
        self.rnd = random.Random()
        self.token = token.strip().strip('"')
        self.channel_id = channel_id.strip()
        self.delay = delay
        self.events = events
        self.limit = limit
        self.until_ms = until_ms
        self.texto, self.tem = texto.strip(), tem
        self.vistas = set()                # ids que já passaram por _delete_msg
        self.stop_flag = threading.Event()
        self.confirm = threading.Event()   # a pessoa clicou em "Confirmar e apagar"
        self.paused = threading.Event()    # ligado = pausado
        self.deleted = 0
        self.skipped = 0
        self.confirmed = False
        self.next_break = self._new_break_at(0)

    def emit(self, kind, **data):
        self.events.put((kind, data))

    def _done(self):
        return self.stop_flag.is_set() or (self.limit is not None and self.deleted >= self.limit)

    def _casa(self, m):
        """Passa no filtro? A busca do Discord é aproximada; quem decide o que é apagado é esta conferência."""
        c = m.get("content") or ""
        if self.texto and self.texto.casefold() not in c.casefold():
            return False
        if self.tem == "file":
            return bool(m.get("attachments"))
        if self.tem == "link":
            return re.search(r"https?://\S", c, re.I) is not None
        return True

    def _wait_confirm(self):
        while not self.stop_flag.is_set():
            if self.confirm.wait(0.2):
                self.confirmed = True
                return True
        return False

    # respiros: de tempos em tempos uma pausa maior, como alguém que levanta da cadeira
    BREAK_EVERY = (35, 70)
    BREAK_LEN = (15, 45)

    def _new_break_at(self, n):
        return n + self.rnd.randint(*self.BREAK_EVERY)

    def _take_break(self):
        secs = self.rnd.uniform(*self.BREAK_LEN)
        self.emit("break", seconds=secs)
        self.emit("log", text=f"Respiro de {secs:.0f}s para não chamar atenção do Discord…", color=MUTED)
        end = time.time() + secs
        while time.time() < end and not self.stop_flag.is_set():
            time.sleep(0.2)
        self.emit("break", seconds=0)

    def _wait_pause(self):
        while self.paused.is_set() and not self.stop_flag.is_set():
            time.sleep(0.2)

    WHERE = "nessa conversa"

    def run(self):
        global _rate_listener
        _rate_listener = lambda s: self.emit("log", text=f"Discord pediu calma, esperando {s:.0f}s…", color=YELLOW)
        try:
            me = request("GET", "/users/@me", self.token)
            self.me_id = me["id"]
            self._body()

            if self.stop_flag.is_set():
                if self.deleted == 0 and not self.confirmed:
                    kind, text = "cancelado", "Cancelado. Nada foi apagado."
                else:
                    kind, text = "parado", f"Parado. {self.deleted} mensagens apagadas."
            elif self.deleted == 0 and self.skipped == 0:
                kind = "vazio"
                text = "Nenhuma mensagem sua nesse período." if self.until_ms else f"Nenhuma mensagem sua {self.WHERE}."
                if self.texto or self.tem:
                    text = text[:-1] + " com esse filtro."
            else:
                kind, text = "ok", f"Pronto! {self.deleted} mensagens apagadas."
                if self.skipped:
                    text += f" {self.skipped} não puderam ser apagadas."
            self.emit("done", text=text, result=kind, complete=self._complete(kind))
        except DiscordError as e:
            self.emit("error", text=str(e))
        except Exception as e:
            self.emit("error", text=f"Erro inesperado: {e}")

    def _complete(self, kind):
        """Terminou tudo (não parou na Quantidade com mensagens sobrando)."""
        if kind == "vazio":
            return True
        found = getattr(self, "found", None)
        return kind == "ok" and (self.limit is None or (found is not None and found <= self.limit))

    def _body(self):
        channel = request("GET", f"/channels/{self.channel_id}", self.token)
        self.guild_id = channel.get("guild_id")
        if channel.get("type") in (1, 3) and is_protected(channel):
            raise DiscordError(PROTECTED_TEXT)
        if channel.get("type") in (1, 3):
            names = ", ".join((r.get("global_name") or r["username"]) for r in channel.get("recipients", []))
            self.name = channel.get("name") or names or "DM"
            self.emit("log", text=f"Conversa com: {names}", color=MUTED)
            self.emit("channel", name=self.name, ctype="DM")
        else:
            self.name = f"#{channel.get('name', self.channel_id)}"
            self.emit("log", text=f"Canal: {self.name}", color=MUTED)
            self.emit("channel", name=self.name, ctype="Canal")

        try:
            self._run_search()
        except SearchUnavailable as e:
            self.emit("log", text=f"Busca rápida indisponível ({e}). Vou ler o canal inteiro, demora mais.",
                      color=YELLOW)
            self._run_scan()

    # --- apagar uma ---
    def _delete_msg(self, m):
        if m.get("type", 0) not in DELETABLE_TYPES:
            return  # mensagem de sistema (entrou na call, fixou mensagem…): não dá pra apagar
        if m["id"] in self.vistas or not self._casa(m):
            return
        self.vistas.add(m["id"])
        self._wait_pause()
        if self.stop_flag.is_set():
            return
        try:
            request("DELETE", f"/channels/{m.get('channel_id') or self.channel_id}/messages/{m['id']}", self.token)
        except DiscordError as e:
            self.skipped += 1
            self.emit("log", text=f"Pulei uma mensagem: {e}", color=YELLOW)
            return
        self.deleted += 1
        preview = (m.get("content") or "[anexo]").replace("\n", " ")
        self.emit("deleted", n=self.deleted, text=preview[:60], id=m["id"], content=m.get("content") or "",
                  attachments=len(m.get("attachments") or []))
        # intervalo com variação: um ritmo menos mecânico chama menos atenção
        time.sleep(self.delay * self.rnd.uniform(0.85, 1.4))
        if self.deleted >= self.next_break and not self._done():
            self._take_break()
            self.next_break = self._new_break_at(self.deleted)

    # --- jeito rápido: a busca do Discord só devolve as SUAS mensagens ---
    def _search(self, max_id, order="desc", channels=None):
        if self.guild_id:
            path = f"/guilds/{self.guild_id}/messages/search?"
            for c in (channels or ([self.channel_id] if self.channel_id else [])):
                path += f"channel_id={c}&"
        else:
            path = f"/channels/{self.channel_id}/messages/search?"
        path += f"author_id={self.me_id}&include_nsfw=true&sort_by=timestamp&sort_order={order}"
        if self.texto:
            path += f"&content={urllib.parse.quote(self.texto)}"
        if self.tem:
            path += f"&has={self.tem}"
        if max_id:
            path += f"&max_id={max_id}"
        if self.until_ms:
            path += f"&min_id={snowflake_from_ms(self.until_ms)}"
        tries = 0
        while not self.stop_flag.is_set():
            res = request("GET", path, self.token)
            # 202: o Discord ainda está indexando essa conversa; ele diz quanto esperar
            if isinstance(res, dict) and "messages" not in res and res.get("retry_after") is not None:
                tries += 1
                if tries > 12:
                    raise DiscordError("O Discord não terminou de indexar essa conversa. Tente de novo daqui a pouco.")
                wait = float(res.get("retry_after") or 2)
                self.emit("log", text=f"Discord preparando a busca, esperando {wait:.0f}s…", color=YELLOW)
                time.sleep(wait + 0.5)
                continue
            return res
        return {"messages": [], "total_results": 0}

    def _hits(self, res, reverse=True):
        seen, hits = set(), []
        for group in res.get("messages") or []:
            for m in (group if isinstance(group, list) else [group]):
                if (m.get("author", {}).get("id") == self.me_id and m.get("channel_id") == self.channel_id
                        and m["id"] not in seen):
                    seen.add(m["id"])
                    hits.append(m)
        hits.sort(key=lambda m: int(m["id"]), reverse=reverse)
        self.fim_pagina = min((m["id"] for m in hits), key=int, default=None)   # daqui sai a próxima página
        return [m for m in hits if self._casa(m)]

    RECENT_PAGES = 3   # lê direto do canal até 300 mensagens mais novas

    def _recent_mine(self, newer_than=None, pages=RECENT_PAGES):
        """As suas mensagens mais novas, lidas direto da conversa (não dependem da busca).
        Para ao chegar em newer_than (id), na data limite ou depois de `pages` páginas."""
        found, before = [], None
        for _ in range(pages):
            q = f"/channels/{self.channel_id}/messages?limit=100" + (f"&before={before}" if before else "")
            try:
                batch = request("GET", q, self.token)
            except Exception:   # sem permissão pra ler o histórico etc.: segue só com a busca
                break
            if not batch:
                break
            for m in batch:
                if newer_than and int(m["id"]) <= int(newer_than):
                    return found
                if self.until_ms and snowflake_ms(m["id"]) < self.until_ms:
                    return found
                if (m.get("author", {}).get("id") == self.me_id and m.get("type", 0) in DELETABLE_TYPES
                        and self._casa(m)):
                    found.append(m)
            before = batch[-1]["id"]
        return found

    def _delete_list(self, msgs):
        for m in msgs:
            if self._done():
                return
            self._delete_msg(m)

    def _run_search(self):
        self.emit("log", text="Procurando suas mensagens…", color=MUTED)
        try:
            res = self._search(None)
        except DiscordError as e:
            raise SearchUnavailable(str(e))
        indexed = int(res.get("total_results") or 0)
        hits = self._hits(res)
        # o que você mandou há pouco e a busca ainda não indexou
        fresh = self._recent_mine(newer_than=hits[0]["id"] if hits else None)
        total = indexed + len(fresh)
        self.found = total
        target = min(total, self.limit) if self.limit else total
        self.emit("total", total=target)
        if total == 0:
            return
        if fresh:
            self.emit("log", text=f"{len(fresh)} mensagens recentes ainda não apareciam na busca, entraram na conta.",
                      color=MUTED)
        top = fresh[0] if fresh else (hits[0] if hits else None)
        self.newest_seen = top["id"] if top else None
        newest = snowflake_ms(top["id"]) if top else None
        oldest = None
        if indexed == 0:
            oldest = snowflake_ms(fresh[-1]["id"])
        elif not self.limit or self.limit >= total:
            try:  # a mais antiga: mesma busca, ordem invertida
                asc = self._hits(self._search(None, order="asc"), reverse=False)
                oldest = snowflake_ms(asc[0]["id"]) if asc else None
            except DiscordError:
                pass
        self.emit("preview", count=target, total=total, newest=newest, oldest=oldest, name=self.name, fast=True)
        if not self._wait_confirm():
            return
        self.emit("log", text=f"Confirmado. Apagando {target} mensagens…", color=TEXT)
        self._delete_list(fresh)
        while not self._done() and indexed:
            hits = self._hits(res)
            if not self.fim_pagina:
                break
            for m in hits:
                if self._done():
                    return
                self._delete_msg(m)
            # próxima página: tudo que for mais antigo que a última vista
            res = self._search(self.fim_pagina)
        self._sweep_live()

    def _sweep_live(self):
        """Ao vivo: apaga também o que você mandou enquanto o CL rodava (até 5 rodadas)."""
        for _ in range(5):
            if self._done() or not self.newest_seen:
                return
            late = self._recent_mine(newer_than=self.newest_seen, pages=2)
            if not late:
                return
            self.newest_seen = late[0]["id"]
            self.emit("log", text=f"Você mandou {len(late)} mensagens enquanto o CL rodava, apagando também.",
                      color=MUTED)
            self.emit("total", total=(self.deleted + len(late)) if not self.limit
                      else min(self.limit, self.deleted + len(late)), live=True)
            self._delete_list(late)

    # --- plano B: lê o canal inteiro (lento em canal grande) ---
    def _run_scan(self):
        self.emit("total", total=self.limit)
        self.emit("preview", count=self.limit, total=None, newest=None, oldest=None, name=self.name, fast=False)
        if not self._wait_confirm():
            return
        before, read = None, 0
        while not self._done():
            q = f"/channels/{self.channel_id}/messages?limit=100" + (f"&before={before}" if before else "")
            batch = request("GET", q, self.token)
            if not batch:
                return
            for m in batch:
                if self._done():
                    return
                if self.until_ms and snowflake_ms(m["id"]) < self.until_ms:
                    return  # chegou na data limite
                if m["author"]["id"] == self.me_id:
                    self._delete_msg(m)
            read += len(batch)
            before = batch[-1]["id"]
            self.emit("scan", count=read)


class GuildWorker(Worker):
    """Apaga as suas mensagens de um servidor inteiro (todos os canais e tópicos), menos os canais em
    `keep`. Usa a busca do servidor: cada mensagem é apagada no canal onde ela está."""

    WHERE = "nesse servidor"

    def __init__(self, token, guild_id, name, keep, delay, events, limit=None, until_ms=None, texto="", tem=""):
        super().__init__(token, "", delay, events, limit, until_ms, texto, tem)
        self.guild_id, self.gname, self.keep = str(guild_id), name, set(keep or ())

    def _body(self):
        self.name = self.gname
        n = len(self.keep)
        self.emit("log", text=f"Servidor: {self.name}" + (f" (menos {n} canal{'is' if n != 1 else ''})" if n else
                                                           " (todos os canais)"), color=MUTED)
        self.emit("channel", name=self.name, ctype="Servidor")
        self._run_guild()

    def _kept(self, m, parents):
        cid = m.get("channel_id")
        return cid in self.keep or parents.get(cid) in self.keep

    def _page(self, res):
        """(todas as minhas da página, as que vão ser apagadas). Mensagens de tópicos contam pelo canal-pai."""
        parents = {t.get("id"): t.get("parent_id") for t in res.get("threads") or []}
        seen, mine = set(), []
        for group in res.get("messages") or []:
            for m in (group if isinstance(group, list) else [group]):
                if m.get("author", {}).get("id") == self.me_id and m["id"] not in seen:
                    seen.add(m["id"])
                    mine.append(m)
        mine.sort(key=lambda m: int(m["id"]), reverse=True)
        go = [m for m in mine if m.get("type", 0) in DELETABLE_TYPES and not self._kept(m, parents) and self._casa(m)]
        return mine, go

    def _run_guild(self):
        self.emit("log", text="Procurando suas mensagens no servidor…", color=MUTED)
        res = self._search(None)
        total = int(res.get("total_results") or 0)
        if self.keep and total:
            try:   # tira da conta o que está nos canais que ficam
                skip = int(self._search(None, channels=sorted(self.keep)).get("total_results") or 0)
                total = max(0, total - skip)
            except DiscordError:
                pass
        self.found = total
        target = min(total, self.limit) if self.limit else total
        self.emit("total", total=target)
        if total == 0:
            return
        mine, go = self._page(res)
        newest = snowflake_ms(go[0]["id"]) if go else None
        oldest = None
        if not self.keep and (not self.limit or self.limit >= total):
            try:
                _, asc = self._page(self._search(None, order="asc"))
                oldest = snowflake_ms(asc[-1]["id"]) if asc else None
            except DiscordError:
                pass
        self.emit("preview", count=target, total=total, newest=newest, oldest=oldest, name=self.name, fast=True)
        if not self._wait_confirm():
            return
        self.emit("log", text=f"Confirmado. Apagando {target} mensagens…", color=TEXT)
        for _ in range(3):   # depois de passar por tudo, confere de novo o que a busca ainda mostra
            before = self.deleted
            while not self._done() and mine:
                for m in go:
                    if self._done():
                        return
                    self._delete_msg(m)
                res = self._search(mine[-1]["id"])
                mine, go = self._page(res)
            if self._done() or self.deleted == before:
                return
            mine, go = self._page(self._search(None))
            if not go:
                return


# ---------- guardar no PC (quem abre pelo zip ou pelo Downloads perde o app e tem que extrair de novo) ----------
EXE = "Abrir CL.exe"


def pasta_pacote():
    """A pasta do "Abrir CL.exe" (o app fica em arquivos\\app dentro dela)."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def pasta_fixa():
    return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "Programs", "CL")


def guardado():
    return os.path.normcase(pasta_pacote()) == os.path.normcase(pasta_fixa())


def guardar_no_pc(mesa=None):
    """Copia o pacote pra pasta fixa e põe um atalho na Área de Trabalho. Só copia o que é do pacote."""
    de, para = pasta_pacote(), pasta_fixa()
    if not guardado():
        os.makedirs(para, exist_ok=True)
        for nome in os.listdir(de):
            a, b = os.path.join(de, nome), os.path.join(para, nome)
            if nome == "arquivos":
                shutil.copytree(a, b, dirs_exist_ok=True)
            elif nome in (EXE, "LEIA-ME.txt") or re.fullmatch(r"(python\d+|vcruntime140(_1)?)\.dll|python\d+\._pth", nome):
                shutil.copy2(a, b)
    ps = ("$ErrorActionPreference='Stop'; $m=$env:CL_MESA; if(!$m){$m=[Environment]::GetFolderPath('Desktop')}; "
          "$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $m 'CL.lnk')); "
          "$s.TargetPath=Join-Path $env:CL_PASTA $env:CL_EXE; $s.WorkingDirectory=$env:CL_PASTA; "
          "$s.IconLocation=Join-Path $env:CL_PASTA 'arquivos\\app\\icone.ico'; $s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], check=True, timeout=40,
                   capture_output=True, creationflags=0x08000000,
                   env={**os.environ, "CL_PASTA": para, "CL_EXE": EXE, "CL_MESA": mesa or ""})


# ---------- interface ----------
def round_rect(c, x1, y1, x2, y2, r, **kw):
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


def hex_rgb(c):
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def mix(c1, c2, t):
    """Mistura duas cores hex (t=0 → c1, t=1 → c2)."""
    a, b = hex_rgb(c1), hex_rgb(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


SKY = None  # o fundo (StarField), criado pelo App


def backdrop(c):
    """Pinta o fundo (espaço + vidro) atrás de um widget, para ele parecer recortado no lugar."""
    c.delete("backdrop")
    if SKY is not None and SKY.glow is not None:
        c.create_image(-c.winfo_x(), -c.winfo_y(), image=SKY.glow, anchor="nw", tags="backdrop")
        c.tag_lower("backdrop")


class CText:
    """Texto desenhado direto no fundo (sem caixa por trás). Aceita .config(text=, fg=) como um Label."""

    def __init__(self, canvas, text, fill, font, anchor="nw", wrap=False, tags=("ui",)):
        self.c, self.wrap = canvas, wrap
        self.id = canvas.create_text(0, 0, text=text, fill=fill, font=font, anchor=anchor, tags=tags)

    def config(self, text=None, fg=None):
        kw = {}
        if text is not None:
            kw["text"] = text
        if fg is not None:
            kw["fill"] = fg
        self.c.itemconfig(self.id, **kw)

    def place(self, x, y, width=None):
        """Posiciona e devolve onde o texto termina embaixo."""
        self.c.coords(self.id, x, y)
        if self.wrap and width:
            self.c.itemconfig(self.id, width=width)
        bb = self.c.bbox(self.id)
        return bb[3] if bb else y


class Inset(tk.Canvas):
    """Painel sólido arredondado (o registro de atividade), coloque widgets em .body."""

    def __init__(self, master, pad=12, radius=12, fill=None):
        super().__init__(master, bg=master.cget("bg"), highlightthickness=0, bd=0, height=10)
        self.pad, self.radius, self.fill = S(pad), S(radius), fill or INSET
        self.body = tk.Frame(self, bg=self.fill)
        self._win = self.create_window(self.pad, self.pad, window=self.body, anchor="nw")
        self.bind("<Configure>", lambda e: self._draw())

    def _draw(self):
        w, h = self.winfo_width(), self.winfo_height()
        self.delete("bg")
        round_rect(self, 1, 1, w - 1, h - 1, self.radius, fill=self.fill, outline=LINE, tags="bg")
        self.tag_lower("bg")
        backdrop(self)
        self.itemconfig(self._win, width=max(1, w - 2 * self.pad), height=max(1, h - 2 * self.pad))


class Field(tk.Canvas):
    """Campo de texto arredondado, com borda azul ao focar e botão opcional de mostrar/ocultar."""

    def __init__(self, master, show="", toggle=False, placeholder=""):
        self.h = S(46)
        super().__init__(master, bg=master.cget("bg"), highlightthickness=0, bd=0, height=self.h)
        self.focused, self.hidden, self.mask = False, bool(show), show
        self.entry = tk.Entry(self, bg=FIELD, fg=TEXT, insertbackground=TEXT, relief="flat", bd=0,
                              font=F_BODY_L, show=show, highlightthickness=0,
                              selectbackground=ACCENT_DIM, selectforeground=TEXT)
        self._ew = self.create_window(S(14), self.h / 2, window=self.entry, anchor="w")
        self.toggle = None
        if toggle:
            self.toggle = tk.Label(self, text="Mostrar", bg=FIELD, fg=MUTED, font=F_SMALL_B, cursor="hand2")
            self._tw = self.create_window(0, self.h / 2, window=self.toggle, anchor="e")
            self.toggle.bind("<Button-1>", self._flip)
            self.toggle.bind("<Enter>", lambda e: self.toggle.config(fg=TEXT))
            self.toggle.bind("<Leave>", lambda e: self.toggle.config(fg=MUTED))
        self.entry.bind("<FocusIn>", lambda e: self._focus(True))
        self.entry.bind("<FocusOut>", lambda e: self._focus(False))
        self.bind("<Button-1>", lambda e: self.entry.focus_set())
        self.bind("<Configure>", lambda e: self._draw())
        self.placeholder, self.ph_on = placeholder, False
        self._show_ph()

    def _show_ph(self):
        if self.placeholder and not self.entry.get():
            self.ph_on = True
            self.entry.config(show="", fg=FAINT)
            self.entry.insert(0, self.placeholder)

    def _focus(self, on):
        if on and self.ph_on:
            self.ph_on = False
            self.entry.delete(0, "end")
            self.entry.config(fg=TEXT, show=self.mask if self.hidden else "")
        elif not on:
            self._show_ph()
        self.focused = on
        self._draw()

    def _flip(self, _e=None):
        self.hidden = not self.hidden
        if not self.ph_on:
            self.entry.config(show=self.mask if self.hidden else "")
        self.toggle.config(text="Mostrar" if self.hidden else "Ocultar")
        self._draw()

    def _draw(self):
        w = self.winfo_width()
        self.delete("bg")
        round_rect(self, 1, 1, w - 1, self.h - 1, S(10), fill=FIELD,
                   outline=ACCENT if self.focused else LINE, width=2 if self.focused else 1, tags="bg")
        self.tag_lower("bg")
        backdrop(self)
        right = S(14)
        if self.toggle:
            self.coords(self._tw, w - S(14), self.h / 2)
            right += self.toggle.winfo_reqwidth() + S(12)
        self.itemconfig(self._ew, width=max(1, w - S(14) - right))

    def get(self):
        return "" if self.ph_on else self.entry.get()

    def set(self, text):
        self.ph_on = False
        self.entry.config(fg=TEXT, show=self.mask if self.hidden else "")
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        if not text and self.focus_get() is not self.entry:
            self._show_ph()


class Button(tk.Canvas):
    """Botão arredondado. kind: 'primary' (azul cheio) ou 'danger' (contorno vermelho, fundo vazado)."""

    STYLES = {
        "primary": dict(fill=ACCENT, hover=ACCENT_HOVER, outline=ACCENT, fg="white"),
        "danger": dict(fill="", hover=RED_TINT, outline=RED, fg=RED),
        "ghost": dict(fill="", hover=FIELD, outline=LINE, fg=TEXT),
    }

    def __init__(self, master, text, command, kind="primary"):
        super().__init__(master, bg=master.cget("bg"), highlightthickness=0, bd=0,
                         height=S(48), takefocus=1, cursor="hand2")
        self.text, self.command, self.st = text, command, self.STYLES[kind]
        self.enabled, self.hover, self.has_focus = True, False, False
        for ev, fn in (("<Enter>", lambda e: self._set("hover", True)),
                       ("<Leave>", lambda e: self._set("hover", False)),
                       ("<FocusIn>", lambda e: self._set("has_focus", True)),
                       ("<FocusOut>", lambda e: self._set("has_focus", False)),
                       ("<Button-1>", self._click), ("<Return>", self._click), ("<space>", self._click),
                       ("<Configure>", lambda e: self._draw())):
            self.bind(ev, fn)

    def _set(self, attr, val):
        setattr(self, attr, val)
        self._draw()

    def _click(self, _e=None):
        if self.enabled:
            self.command()

    def set_enabled(self, on):
        self.enabled = on
        self.config(cursor="hand2" if on else "arrow", takefocus=1 if on else 0)
        self._draw()

    def set_label(self, text, kind=None, enabled=True):
        self.text = text
        if kind:
            self.st = self.STYLES[kind]
        self.set_enabled(enabled)

    def _draw(self):
        w, h = self.winfo_width(), self.winfo_height()
        self.delete("all")
        if self.enabled:
            fill = self.st["hover"] if self.hover else self.st["fill"]
            outline, fg = self.st["outline"], self.st["fg"]
        else:
            fill, outline, fg = "", LINE, FAINT
        backdrop(self)
        if self.has_focus and self.enabled:
            round_rect(self, 1, 1, w - 1, h - 1, S(14), fill="", outline=TEXT, width=2)
        round_rect(self, S(4), S(4), w - S(4), h - S(4), S(11), fill=fill, outline=outline, width=2)
        self.create_text(w / 2, h / 2, text=self.text, fill=fg, font=F_BTN)


class Slider(tk.Canvas):
    """Controle deslizante arredondado (aceita mouse e setas do teclado)."""

    def __init__(self, master, lo, hi, value, step, command):
        super().__init__(master, bg=master.cget("bg"), highlightthickness=0, bd=0,
                         height=S(30), takefocus=1, cursor="hand2")
        self.lo, self.hi, self.step, self.command = lo, hi, step, command
        self.value, self.has_focus = value, False
        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<Button-1>", self._from_x)
        self.bind("<B1-Motion>", self._from_x)
        self.bind("<Left>", lambda e: self.set(self.value - self.step))
        self.bind("<Right>", lambda e: self.set(self.value + self.step))
        self.bind("<FocusIn>", lambda e: self._focus(True))
        self.bind("<FocusOut>", lambda e: self._focus(False))

    def _focus(self, on):
        self.has_focus = on
        self._draw()

    def _from_x(self, e):
        self.focus_set()
        pad, w = S(11), self.winfo_width()
        frac = min(1, max(0, (e.x - pad) / max(1, w - 2 * pad)))
        self.set(self.lo + frac * (self.hi - self.lo))

    def set(self, v):
        v = round(min(self.hi, max(self.lo, v)) / self.step) * self.step
        self.value = round(v, 2)
        self._draw()
        self.command(self.value)

    def _draw(self):
        w, h = self.winfo_width(), self.winfo_height()
        pad, cy, th = S(11), h / 2, S(6)
        x = pad + (self.value - self.lo) / (self.hi - self.lo) * (w - 2 * pad)
        self.delete("all")
        backdrop(self)
        round_rect(self, pad, cy - th / 2, w - pad, cy + th / 2, th / 2, fill=FIELD, outline="")
        round_rect(self, pad, cy - th / 2, max(x, pad + th), cy + th / 2, th / 2, fill=ACCENT, outline="")
        r = S(9)
        if self.has_focus:
            self.create_oval(x - r - S(4), cy - r - S(4), x + r + S(4), cy + r + S(4), fill=ACCENT_DIM, outline="")
        self.create_oval(x - r, cy - r, x + r, cy + r, fill=TEXT, outline=ACCENT, width=S(3))


class Bar(tk.Canvas):
    """Barra de progresso arredondada."""

    def __init__(self, master):
        super().__init__(master, bg=master.cget("bg"), highlightthickness=0, bd=0, height=S(10))
        self.frac, self.target, self.color = 0.0, 0.0, ACCENT
        self.bind("<Configure>", lambda e: self._draw())

    def set(self, frac, color=ACCENT, instant=False):
        """Anda até o novo valor com desaceleração suave (em vez de pular)."""
        self.target, self.color = min(1.0, max(0.0, frac)), color
        if instant or self.target < self.frac:
            self.frac = self.target
            self._draw()
        elif not getattr(self, "_anim", None):
            self._step()

    def _step(self):
        self._anim = None
        self.frac += (self.target - self.frac) * 0.18
        if abs(self.target - self.frac) < 0.002:
            self.frac = self.target
        self._draw()
        if self.frac != self.target:
            self._anim = self.after(16, self._step)

    def _draw(self):
        w, h = self.winfo_width(), self.winfo_height()
        self.delete("all")
        backdrop(self)
        round_rect(self, 0, 0, w, h, h / 2, fill=FIELD, outline="")
        if self.frac > 0:
            x = max(h, w * self.frac)
            round_rect(self, 0, 0, x, h, h / 2, fill=self.color, outline="")
            # brilho na ponta da barra
            self.create_oval(x - h * 1.1, -h * 0.1, x + h * 0.1, h * 1.1, fill=mix(self.color, "#ffffff", 0.35),
                             outline="")


class StarField(tk.Canvas):
    """Fundo animado: espaço preto com estrelas em 3 profundidades, um sopro de nebulosa,
    estrela cadente de vez em quando e painéis de vidro fosco (os cartões) por cima."""

    FPS = 30
    # (velocidade px/quadro a 96 dpi, raio, cores, estrelas por 100 mil px²)
    LAYERS = (
        (0.05, 0.6, ("#262830", "#1f2128", "#22252e"), 24),
        (0.14, 0.9, ("#6b707c", "#858a96", "#5c6688"), 9),
        (0.32, 1.25, ("#e9ebf0", "#ffffff", "#c4cdf0"), 2.5),
    )
    # nebulosa: (centro x, centro y, raio — fração da janela, cor). Só um sopro: o fundo é preto.
    BLOBS = ((0.95, 0.0, 0.5, (9, 14, 38)),
             (0.0, 0.75, 0.4, (5, 6, 14)))

    def __init__(self, master):
        super().__init__(master, bg=BG, highlightthickness=0, bd=0)
        import random
        self.rnd = random.Random()
        self.stars = []          # [id, x, y, camada, raio, atrás_do_vidro]
        self.w = self.h = 0
        self.glow = None
        self.panels = []         # cartões de vidro: (x1, y1, x2, y2, raio)
        self._glow_key = None
        self._glow_job = None
        self._glow_cache = {}    # (tamanho, cartões) -> imagem pronta: trocar de tela não regera
        self._base_cache = {}    # nebulosa sem os cartões, por tamanho (guarda alguns: janela normal e cheia)
        self._last_change = 0.0
        self.listeners = []      # widgets que redesenham quando o fundo muda
        self.meteor = None
        self.next_meteor = time.time() + self.rnd.uniform(4, 8)
        self.bind("<Configure>", self._resize)
        self.after(1000 // self.FPS, self._tick)

    # --- tamanho e painéis ---
    def _resize(self, e):
        self.w, self.h = e.width, e.height
        self._populate()

    def set_panels(self, panels):
        """Chamado pelo layout. Regera o fundo quando o tamanho ou os cartões mudam."""
        self.panels = panels
        self.delete("panel")
        for x1, y1, x2, y2, r in panels:
            round_rect(self, x1, y1, x2, y2, r, fill="", outline=GLASS_LINE, tags="panel")
        self._restack()
        key = (self.w, self.h, tuple(panels))
        if key == self._glow_key:
            return
        if self._glow_job:
            self.after_cancel(self._glow_job)
            self._glow_job = None
        if key in self._glow_cache:
            self._show_glow(key)
            return
        # mudança de uma vez só (maximizar, restaurar, trocar de tela): o fundo novo sai junto com o resto,
        # sem mostrar nem um quadro com o fundo velho desalinhado. Arrastando a borda, chegam vários
        # seguidos: aí espera a pessoa parar um instante para não travar o arrasto.
        now = time.time()
        single = now - self._last_change > 0.25
        self._last_change = now
        if self.glow is None or single:
            self._make_glow()
        else:
            self._glow_job = self.after(40, self._make_glow)

    def _restack(self):
        self.tag_lower("glow")
        self.tag_raise("panel")
        self.tag_raise("ui")

    def _populate(self):
        area = self.w * self.h / 100000
        for li, (_sp, r, colors, dens) in enumerate(self.LAYERS):
            have = sum(1 for s in self.stars if s[3] == li)
            for _ in range(int(area * dens) - have):
                x, y = self.rnd.uniform(0, self.w), self.rnd.uniform(0, self.h)
                rr = r * SCALE
                sid = self.create_oval(x - rr, y - rr, x + rr, y + rr, fill=self.rnd.choice(colors),
                                       outline="", tags=("star", f"L{li}"))
                self.stars.append([sid, x, y, li, rr, None])
        self._restack()

    def _behind_glass(self, x, y):
        for x1, y1, x2, y2, _r in self.panels:
            if x1 <= x <= x2 and y1 <= y <= y2:
                return True
        return False

    # --- fundo: nebulosa + vidro, gerado em meia resolução e ampliado 2x ---
    # o fundo é um degradê bem suave: calcular 1 a cada 4 pixels e ampliar fica igual e é ~4x mais rápido
    GLOW_STEP = 4

    def _nebula(self, gw, gh):
        """Nebulosa em baixa resolução (só depende do tamanho, fica guardada)."""
        import math
        if (gw, gh) in self._base_cache:
            return self._base_cache[(gw, gh)]
        br, bg_, bb = hex_rgb(BG)
        rows = [[(br, bg_, bb)] * gw for _ in range(gh)]
        for bx, by, brad, (cr, cg, cb) in self.BLOBS:
            rad = brad * max(gw, gh)
            gx = [math.exp(-((x - bx * gw) / rad) ** 2 * 3.0) for x in range(gw)]
            gy = [math.exp(-((y - by * gh) / rad) ** 2 * 3.0) for y in range(gh)]
            for y in range(gh):
                ky = gy[y]
                if ky < 0.002:
                    continue
                row = rows[y]
                rows[y] = [(r + cr * k, g + cg * k, b + cb * k) if (k := gx[x] * ky) >= 0.002 else (r, g, b)
                           for x, (r, g, b) in enumerate(row)]
        rows = [bytes(int(c) for p in row for c in p) for row in rows]   # RGB pronto, 3 bytes por pixel
        if len(self._base_cache) >= 4:
            self._base_cache.clear()
        self._base_cache[(gw, gh)] = rows
        return rows

    def _make_glow(self):
        import math
        self._glow_job = None
        w, h = max(2, self.w), max(2, self.h)
        key = (self.w, self.h, tuple(self.panels))
        st = self.GLOW_STEP
        gw, gh = w // st + 1, h // st + 1
        px = list(self._nebula(gw, gh))   # só as linhas que os cartões tocam viram cópia editável
        # vidro: mistura a cor do vidro por cima do que está atrás, com borda suave
        gr, gg, gb = hex_rgb(GLASS)
        A = GLASS_ALPHA
        for x1, y1, x2, y2, rad in self.panels:
            x1, y1, x2, y2, rad = x1 / st, y1 / st, x2 / st, y2 / st, rad / st
            cx, cy, hx, hy = (x1 + x2) / 2, (y1 + y2) / 2, (x2 - x1) / 2 - rad, (y2 - y1) / 2 - rad
            xs = range(max(0, int(x1) - 1), min(gw, int(x2) + 2))
            for y in range(max(0, int(y1) - 1), min(gh, int(y2) + 2)):
                qy = abs(y + 0.5 - cy) - hy
                row = px[y]
                if not isinstance(row, bytearray):
                    row = px[y] = bytearray(row)
                for x in xs:
                    qx = abs(x + 0.5 - cx) - hx
                    if qx <= 0 and qy <= 0:      # miolo do cartão: cobertura total, sem conta de borda
                        a = A
                    else:
                        d = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - rad
                        cov = 0.5 - d
                        if cov <= 0:
                            continue
                        a = A * (cov if cov < 1 else 1)
                    i = 3 * x
                    r, g, b = row[i], row[i + 1], row[i + 2]
                    row[i], row[i + 1], row[i + 2] = (int(r + (gr - r) * a), int(g + (gg - g) * a),
                                                      int(b + (gb - b) * a))
        # imagem PPM binária: o Tk carrega bem mais rápido do que a lista de cores em texto
        img = tk.PhotoImage(data=b"P6 %d %d 255\n" % (gw, gh) + b"".join(px), format="PPM")
        if len(self._glow_cache) > 8:
            self._glow_cache.clear()
        self._glow_cache[key] = img.zoom(st)
        self._show_glow(key)

    def _show_glow(self, key):
        self._glow_key = key
        self.glow = self._glow_cache[key]
        if self.find_withtag("glow"):
            self.itemconfig("glow", image=self.glow)
        else:
            self.create_image(0, 0, image=self.glow, anchor="nw", tags="glow")
        self._restack()
        for wdg in self.listeners:
            try:
                wdg._draw()
            except tk.TclError:
                pass

    # --- animação ---
    def _tick(self):
        try:
            sc = SCALE
            if not hasattr(self, "_acc"):
                self._acc = [[0.0, 0.0] for _ in self.LAYERS]
            for li, layer in enumerate(self.LAYERS):
                acc = self._acc[li]
                acc[0] += layer[0] * sc
                acc[1] += layer[0] * sc * 0.18
                dx, dy = int(acc[0]), int(acc[1])
                if not dx and not dy:
                    continue                      # ainda não andou um pixel: nada a redesenhar
                acc[0] -= dx
                acc[1] -= dy
                self.move(f"L{li}", -dx, dy)
                for st in self.stars:
                    if st[3] != li:
                        continue
                    sid, x, y, _li, rr, behind = st
                    x -= dx
                    y += dy
                    if x < -4 or y > self.h + 4:
                        if x < -4:
                            x, y = self.w + 4, self.rnd.uniform(0, self.h)
                        else:
                            x, y = self.rnd.uniform(0, self.w), -4
                        self.coords(sid, x - rr, y - rr, x + rr, y + rr)
                    st[1], st[2] = x, y
                    now_behind = self._behind_glass(x, y)
                    if now_behind != behind:
                        st[5] = now_behind
                        col = self.rnd.choice(layer[2])
                        self.itemconfig(sid, fill=mix(col, GLASS, GLASS_ALPHA) if now_behind else col)
            # cintilar (só as que estão no espaço aberto), umas poucas por segundo
            if self.stars and self.rnd.random() < 0.6:
                st = self.rnd.choice(self.stars)
                if not st[5]:
                    self.itemconfig(st[0], fill=self.rnd.choice(self.LAYERS[st[3]][2]))
            self._meteor_step()
        except tk.TclError:
            return
        self.after(1000 // self.FPS, self._tick)

    METEOR_LOOK = (("#2b2e38", 9, 1), ("#8a93b0", 5, 1.4), ("#f2f4fa", 2, 1.8))

    def _meteor_step(self):
        now = time.time()
        if self.meteor is None:
            if now >= self.next_meteor and self.w > 0:
                x = self.rnd.uniform(self.w * 0.35, self.w * 1.05)
                y = self.rnd.uniform(-S(20), self.h * 0.35)
                self.meteor = dict(x=x, y=y, t=0, life=self.rnd.randint(22, 32),
                                   dx=-S(self.rnd.uniform(9, 12)), dy=S(self.rnd.uniform(3.5, 5)))
                # as 3 linhas são criadas uma vez e só mudam de lugar a cada quadro
                if not self.find_withtag("meteor"):
                    for _col, _l, width in self.METEOR_LOOK:
                        self.create_line(0, 0, 0, 0, width=S(width), capstyle="round", tags="meteor",
                                         state="hidden")
                    self.tag_lower("meteor", "panel") if self.find_withtag("panel") else None
            return
        m = self.meteor
        m["t"] += 1
        if m["t"] > m["life"]:
            self.itemconfig("meteor", state="hidden")
            self.meteor = None
            self.next_meteor = now + self.rnd.uniform(9, 18)
            return
        m["x"] += m["dx"]
        m["y"] += m["dy"]
        fade = min(1, m["t"] / 6, (m["life"] - m["t"]) / 8)
        if self._behind_glass(m["x"], m["y"]):
            fade *= 1 - GLASS_ALPHA          # atrás do vidro, fica apagada
        for lid, (col, length, _w) in zip(self.find_withtag("meteor"), self.METEOR_LOOK):
            self.coords(lid, m["x"] - m["dx"] * length * 0.9, m["y"] - m["dy"] * length * 0.9, m["x"], m["y"])
            self.itemconfig(lid, fill=mix(BG, col, fade), state="normal")


def style_titlebar(win, repaint=False):
    """Barra de título escura. Windows 11: pinta com as cores do app. Windows 10: só dá pra ligar o
    modo escuro, e ele só aparece depois que o Windows redesenha a moldura (repaint=True)."""
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        hwnd = user32.GetParent(win.winfo_id()) or win.winfo_id()
        dwmapi = ctypes.windll.dwmapi
        dwmapi.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]

        def dwm(attr, value):
            v = ctypes.c_int(value)
            return dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v)) == 0

        def colorref(c):
            r, g, b = hex_rgb(c)
            return r | (g << 8) | (b << 16)

        if not dwm(20, 1):          # modo escuro (Windows 10 2004+ e 11)
            dwm(19, 1)              # o mesmo, no Windows 10 mais antigo (1809–1909)
        dwm(35, colorref(BG))       # cor da barra (só Windows 11)
        dwm(36, colorref(MUTED))    # cor do texto do título (só Windows 11)
        dwm(34, colorref(LINE))     # cor da borda da janela (só Windows 11)
        if repaint and sys.getwindowsversion().build < 22000:
            # Windows 10: força o redesenho da moldura, senão a barra continua branca
            flags = 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020   # NOSIZE|NOMOVE|NOZORDER|NOACTIVATE|FRAMECHANGED
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, flags)
            w, h = win.winfo_width(), win.winfo_height()
            win.geometry(f"{w + 1}x{h}")
            win.update_idletasks()
            win.geometry(f"{w}x{h}")
    except Exception:
        pass


class Check(tk.Canvas):
    """Caixinha de marcar arredondada."""

    def __init__(self, master, text, value=True, on_change=None):
        f = tkfont.Font(font=F_BODY)
        super().__init__(master, bg=master.cget("bg"), highlightthickness=0, bd=0, height=S(26),
                         width=S(30) + f.measure(text) + S(4), takefocus=1, cursor="hand2")
        self.text, self.value, self.has_focus, self.on_change = text, value, False, on_change
        self.bind("<Button-1>", self.toggle)
        self.bind("<space>", self.toggle)
        self.bind("<FocusIn>", lambda e: self._focus(True))
        self.bind("<FocusOut>", lambda e: self._focus(False))
        self.bind("<Configure>", lambda e: self._draw())

    def _focus(self, on):
        self.has_focus = on
        self._draw()

    def set(self, v):
        self.value = bool(v)
        self._draw()

    def toggle(self, _e=None):
        self.value = not self.value
        self._draw()
        if self.on_change:
            self.on_change(self.value)

    def _draw(self):
        h, b = self.winfo_height(), S(18)
        y0 = (h - b) / 2
        self.delete("all")
        backdrop(self)
        if self.has_focus:
            round_rect(self, 0, y0 - S(3), b + S(4), y0 + b + S(3), S(7), fill="", outline=ACCENT_HOVER, width=1)
        round_rect(self, S(2), y0, S(2) + b, y0 + b, S(5), fill=ACCENT if self.value else FIELD,
                   outline=ACCENT if self.value else LINE)
        if self.value:
            x = S(2)
            self.create_line(x + b * .26, y0 + b * .52, x + b * .44, y0 + b * .7, x + b * .76, y0 + b * .32,
                             fill="white", width=max(2, S(2)), capstyle="round", joinstyle="round")
        self.create_text(b + S(12), h / 2, text=self.text, fill=MUTED, font=F_BODY, anchor="w")


# ---------- dados salvos no PC ----------
APP_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "CL")
HIST_FILE = os.path.join(APP_DIR, "historico.dat")      # criptografado pelo Windows
OLD_HIST_FILE = os.path.join(APP_DIR, "historico.json")  # versão antiga, em texto puro (migra sozinho)
TOKEN_FILE = os.path.join(APP_DIR, "conta.dat")
CONSENT_FILE = os.path.join(APP_DIR, "aceite.txt")


# ---------- key (igual ao Mira e ao Otimizador) ----------
# O servidor (Site Samufado, /api/cl/licenca e /ping) prende cada key no 1º PC que ativar e devolve um token
# ASSINADO. Aqui só tem a chave pública: dá pra conferir o token, mas não dá pra fabricar um. O token só vale
# neste PC (leva o HWID), só no CL (p = "cl") e por 3 dias sem internet. Keys do CL começam com CL-.
LIC_SERVIDOR = "https://samufado.painel-staff.workers.dev/api/cl/licenca"
LIC_PING = "https://samufado.painel-staff.workers.dev/api/cl/ping"
LIC_PREFIXO = "CL"
LIC_EXEMPLO = "CL-XXXXX-XXXXX-XXXXX-XXXXX"
# chave pública ECDSA P-256 (a privada fica só na Vercel) — a mesma do Mira e do Otimizador
LIC_CHAVE_PUBLICA = ("MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEeKBQIIi4z2nyTILNZ9xwEljohSFXfn7lrMWJ5GGi9/+qvr3Yj2lrSdbgMlj/"
                     "yYG7c80xEDVmejNa/bsid7Bsug==")
# PCs do Samufado (mesma lista do Comum\AppInfo.cs): o Perfil mostra o selo "Dono"
DONO_HWIDS = {"9a782e75aaac90bb936ba24926fdf903276ce178bf9810df7c8e8f3c23cf3a2e"}

# curva P-256 (conferir a assinatura sem biblioteca de fora)
_P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
_N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
_A = _P - 3
_G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
      0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)


def _ec_add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    (x1, y1), (x2, y2) = p1, p2
    if x1 == x2:
        if (y1 + y2) % _P == 0:
            return None
        m = (3 * x1 * x1 + _A) * pow(2 * y1, -1, _P) % _P
    else:
        m = (y2 - y1) * pow(x2 - x1, -1, _P) % _P
    x3 = (m * m - x1 - x2) % _P
    return x3, (m * (x1 - x3) - y1) % _P


def _ec_mul(k, pt):
    r = None
    while k:
        if k & 1:
            r = _ec_add(r, pt)
        pt = _ec_add(pt, pt)
        k >>= 1
    return r


def _b64u(s):
    s = s.replace("-", "+").replace("_", "/")
    return base64.b64decode(s + "=" * (-len(s) % 4))


def ecdsa_ok(corpo, sig):
    """Confere assinatura ECDSA P-256 / SHA-256 (formato r||s, 64 bytes) com a chave pública do servidor."""
    try:
        der = base64.b64decode(LIC_CHAVE_PUBLICA)
        q = (int.from_bytes(der[-64:-32], "big"), int.from_bytes(der[-32:], "big"))
        if len(sig) != 64:
            return False
        r, s = int.from_bytes(sig[:32], "big"), int.from_bytes(sig[32:], "big")
        if not (0 < r < _N and 0 < s < _N):
            return False
        z = int.from_bytes(hashlib.sha256(corpo).digest(), "big")
        w = pow(s, -1, _N)
        pt = _ec_add(_ec_mul(z * w % _N, _G), _ec_mul(r * w % _N, q))
        return pt is not None and pt[0] % _N == r
    except Exception:
        return False


_HWID = None


def lic_hwid():
    """Mesmo cálculo do Mira e do Otimizador: o painel reconhece o PC do dono nos 3."""
    global _HWID
    if _HWID:
        return _HWID
    import ctypes
    import winreg
    guid, serial, cpu = "", 0, ""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            guid = winreg.QueryValueEx(k, "MachineGuid")[0] or ""
    except OSError:
        pass
    try:
        raiz = os.path.splitdrive(os.environ.get("SystemRoot", "C:\\Windows"))[0] + "\\"
        n = ctypes.c_uint32(0)
        ctypes.windll.kernel32.GetVolumeInformationW(ctypes.c_wchar_p(raiz), None, 0, ctypes.byref(n),
                                                      None, None, None, 0)
        serial = n.value
    except Exception:
        pass
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            cpu = winreg.QueryValueEx(k, "ProcessorNameString")[0] or ""
    except OSError:
        pass
    _HWID = hashlib.sha256(f"mira-hwid|{guid}|{serial:08X}|{cpu.strip()}".encode("utf-8")).hexdigest()
    return _HWID


class Licenca:
    """Key do CL (porte do Licenca.cs do Otimizador). Estado guardado em licenca.json na pasta do CL."""
    atual = None              # dados do token válido agora (None = precisa ativar/checar)
    ping_recusado = False     # servidor recusou o "vivo": confere já
    OK, RECUSADA, SEM_CONEXAO = "ok", "recusada", "sem_conexao"

    @staticmethod
    def _arquivo():
        return os.path.join(APP_DIR, "licenca.json")

    # Antes o licenca.json era regravado por cima: se o PC desligava no meio, a key sumia e o app pedia de novo
    # (28/12/2026). Agora grava num arquivo novo e troca, e guarda uma reserva. Igual nos 4 apps (Comum\ArquivoSeguro.cs).
    _trava = threading.RLock()     # a janela e as checagens de fundo mexem no mesmo arquivo
    _ultimo = None                 # último conteúdo bom, com o app aberto

    @staticmethod
    def _reserva():
        return os.path.join(APP_DIR, "licenca-reserva.json")

    @staticmethod
    def _abrir(arquivo):
        """None se o arquivo não existir, estiver cortado ou sem key."""
        try:
            with open(arquivo, encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, dict) and d.get("key") else None
        except (OSError, ValueError):
            return None

    @staticmethod
    def _trocar(arquivo, texto):
        os.makedirs(APP_DIR, exist_ok=True)
        novo = f"{arquivo}.{os.getpid()}.tmp"
        try:
            with open(novo, "w", encoding="utf-8") as f:
                f.write(texto)
                f.flush()
                os.fsync(f.fileno())
            for i in range(6):
                try:
                    os.replace(novo, arquivo)
                    return
                except PermissionError:                      # antivírus ou outra cópia do app com o arquivo aberto
                    if i == 5:
                        raise
                    time.sleep(0.04)
        finally:
            try:
                os.remove(novo)
            except OSError:
                pass

    @classmethod
    def ler(cls):
        with cls._trava:
            return cls._abrir(cls._arquivo()) or cls._abrir(cls._reserva()) or (dict(cls._ultimo) if cls._ultimo else None)

    @classmethod
    def gravar(cls, d):
        with cls._trava:
            cls._ultimo = dict(d)
            texto = json.dumps(d)
            try:
                cls._trocar(cls._arquivo(), texto)
            except OSError as e:
                log_cl(f"Licença (gravar): {e}")
            r = cls._abrir(cls._reserva()) or {}
            if r.get("key") != d.get("key") or r.get("token") != d.get("token"):
                try:
                    cls._trocar(cls._reserva(), texto)
                except OSError as e:
                    log_cl(f"Licença (reserva): {e}")

    @classmethod
    def key_salva(cls):
        k = (cls.ler() or {}).get("key") or ""
        return k or None

    @classmethod
    def perfil_salvo(cls):
        return (cls.ler() or {}).get("perfil")

    @classmethod
    def ultima_checagem(cls):
        c = (cls.ler() or {}).get("checado") or 0
        return c / 1000 if c > 0 else None

    @staticmethod
    def conferir(token, agora):
        """Devolve (dados, motivo). dados=None quando o token não vale."""
        try:
            partes = token.split(".")
            if len(partes) != 2:
                return None, "formato"
            if not ecdsa_ok(partes[0].encode("ascii"), _b64u(partes[1])):
                return None, "assinatura"
            d = json.loads(_b64u(partes[0]).decode("utf-8"))
            if d.get("p") != "cl":
                return None, "produto"                       # token do Mira ou do Otimizador
            if d.get("h") != lic_hwid():
                return None, "pc"                            # token de outro PC
            if agora > d.get("ate", 0):
                return None, "offline"                       # passou do tempo offline
            if d.get("exp", 0) and agora > d["exp"]:
                return None, "vencida"
            if agora < d.get("em", 0) - 3_600_000:
                return None, "relogio"                       # relógio atrasado de propósito
            return d, ""
        except Exception as e:
            return None, f"erro: {e}"

    @classmethod
    def carregar_local(cls):
        with cls._trava:
            cls.atual = cls._ler_valida()
            return cls.atual is not None

    @classmethod
    def _ler_valida(cls):
        s = cls.ler()
        if not s or not s.get("token"):
            return None
        agora = int(time.time() * 1000)
        if s.get("visto", 0) > 0 and agora < s["visto"] - 3_600_000:
            return None                                      # relógio voltou: pede checagem online
        d, _m = cls.conferir(s["token"], agora)
        if d is None:
            return None
        if agora > s.get("visto", 0):
            s["visto"] = agora
            cls.gravar(s)
        return d

    @staticmethod
    def _post(url, corpo, timeout):
        req = urllib.request.Request(url, data=json.dumps(corpo).encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/json", "User-Agent": f"CL/{APP_VERSION}"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    @classmethod
    def ativar(cls, key):
        """Ativa (ou re-checa) a key. Devolve (status, mensagem)."""
        key = key.strip()
        try:
            code, raw = cls._post(LIC_SERVIDOR, {"key": key, "hwid": lic_hwid(), "versao": APP_VERSION}, 15)
        except Exception as e:
            log_cl(f"Licença: {e}")
            return cls.SEM_CONEXAO, "Sem conexão com o servidor de keys. Confira a internet."
        try:
            j = json.loads(raw.decode("utf-8"))
        except Exception:
            j = {}
        if j.get("ok") and j.get("token"):
            agora = int(time.time() * 1000)
            d, motivo = cls.conferir(j["token"], agora)
            if d is None:
                log_cl(f"Licença: token recusado ({motivo}).")
                txt = ("O relógio do Windows está diferente do servidor. Ligue \"Definir horário automaticamente\" "
                       "e confira o fuso.") if motivo in ("relogio", "offline", "vencida") \
                    else "O servidor respondeu algo inválido. Atualize o CL."
                return cls.RECUSADA, f"{txt} (código: {motivo})"
            with cls._trava:
                s = cls.ler() or {}
                s["perfil"] = j.get("perfil") or (s.get("perfil") if s.get("key") == key else None)
                s.update(key=key, token=j["token"], visto=max(s.get("visto", 0), agora), checado=agora)
                cls.gravar(s)
                cls.atual = d
            return cls.OK, ""
        # Só o NOSSO servidor recusa key, e sempre manda o campo "erro". 429, 5xx ou resposta sem "erro"
        # (ex.: 402 da Vercel com a conta pausada, 15/12/2026) = "sem conexão": não derruba quem já tem licença.
        if code == 429 or code >= 500 or not j.get("erro"):
            return cls.SEM_CONEXAO, j.get("msg") or "Servidor de keys fora do ar. Tente de novo em instantes."
        return cls.RECUSADA, j.get("msg") or "Key recusada."

    @classmethod
    def revalidar(cls):
        """Checagem de fundo. Só apaga a licença se o servidor disser NÃO com todas as letras."""
        k = cls.key_salva()
        if not k:
            cls.atual = None
            return cls.RECUSADA, "Sem key."
        st, msg = cls.ativar(k)
        if st == cls.RECUSADA:
            with cls._trava:
                cls.atual = None
                s = cls.ler()
                if s:
                    s["token"] = ""                          # a key fica salva pra não ter que colar de novo
                    cls.gravar(s)
        elif st == cls.SEM_CONEXAO:
            cls.carregar_local()                             # continua valendo até o "ate" do token
        return st, msg

    @classmethod
    def ping(cls, evento, timeout=8):
        """Avisa o servidor: "abriu", "vivo" ou "fechou". Nunca trava nem dá erro."""
        k = cls.key_salva()
        if not k or cls.atual is None:
            return
        try:
            code, _raw = cls._post(LIC_PING, {"key": k, "hwid": lic_hwid(), "evento": evento,
                                              "versao": APP_VERSION}, timeout)
            if code == 403:
                cls.ping_recusado = True                     # key apagada, banida ou de outro PC
        except Exception:
            pass


def log_cl(msg):
    """Log simples em texto (igual ao log.txt do Mira e do Otimizador)."""
    try:
        os.makedirs(APP_DIR, exist_ok=True)
        with open(os.path.join(APP_DIR, "log.txt"), "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except OSError:
        pass



def _dpapi(data, protect):
    """Criptografa/descriptografa com a proteção do Windows: só a sua conta do Windows abre."""
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buf = ctypes.create_string_buffer(data, len(data))
    blob_in = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    blob_out = BLOB()
    crypt = ctypes.windll.crypt32
    fn = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    if not fn(ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)):
        raise OSError("Não deu pra proteger os dados.")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(blob_out.pbData, ctypes.c_void_p))


def save_token(token):
    os.makedirs(APP_DIR, exist_ok=True)
    with open(TOKEN_FILE, "wb") as f:
        f.write(base64.b64encode(_dpapi(token.encode(), True)))


def load_token():
    try:
        with open(TOKEN_FILE, "rb") as f:
            return _dpapi(base64.b64decode(f.read()), False).decode()
    except Exception:
        return None


def forget_token():
    try:
        os.remove(TOKEN_FILE)
    except OSError:
        pass


def _valid_history(d):
    return isinstance(d, dict) and isinstance(d.get("runs"), list)


def load_history():
    if os.path.exists(HIST_FILE):
        try:
            with open(HIST_FILE, "rb") as f:
                d = json.loads(_dpapi(base64.b64decode(f.read()), False).decode("utf-8"))
            if _valid_history(d):
                return d
        except Exception:
            pass
        # não abriu (corrompido ou de outro usuário do Windows): guarda de lado em vez de sobrescrever
        try:
            os.replace(HIST_FILE, HIST_FILE + f".nao-abriu-{int(time.time())}")
        except OSError:
            pass
    if os.path.exists(OLD_HIST_FILE):
        try:
            with open(OLD_HIST_FILE, encoding="utf-8") as f:
                d = json.load(f)
            if _valid_history(d):
                save_history(d)            # migra para o formato criptografado
                os.remove(OLD_HIST_FILE)   # e apaga a cópia em texto puro
                return d
        except Exception:
            pass
    return {"runs": []}


def save_history(data):
    os.makedirs(APP_DIR, exist_ok=True)
    raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
    tmp = HIST_FILE + ".tmp"
    with open(tmp, "wb") as f:
        f.write(base64.b64encode(_dpapi(raw, True)))
    os.replace(tmp, HIST_FILE)


# ---------- foto do perfil ----------
def fetch_avatar(user, size):
    uid, av = user["id"], user.get("avatar")
    px = 64 if size <= 64 else 128
    if av:
        url = f"https://cdn.discordapp.com/avatars/{uid}/{av}.png?size={px}"
    else:
        url = f"https://cdn.discordapp.com/embed/avatars/{(int(uid) >> 22) % 6}.png"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return base64.b64encode(r.read()).decode()


def round_avatar(b64, size):
    """Redimensiona a foto (média por área) e recorta em círculo."""
    src = tk.PhotoImage(data=b64)
    sw, sh = src.width(), src.height()
    rows = []
    for y in range(size):
        y0 = int(y * sh / size)
        y1 = max(y0 + 1, int((y + 1) * sh / size))
        ys = range(y0, y1, max(1, (y1 - y0) // 3))
        row = []
        for x in range(size):
            x0 = int(x * sw / size)
            x1 = max(x0 + 1, int((x + 1) * sw / size))
            r = g = b = n = 0
            for yy in ys:
                for xx in range(x0, x1, max(1, (x1 - x0) // 3)):
                    p = src.get(xx, yy)
                    r, g, b, n = r + p[0], g + p[1], b + p[2], n + 1
            row.append("#%02x%02x%02x" % (r // n, g // n, b // n))
        rows.append("{" + " ".join(row) + "}")
    img = tk.PhotoImage(width=size, height=size)
    img.put(" ".join(rows))
    c = size / 2
    for y in range(size):
        for x in range(size):
            if (x + 0.5 - c) ** 2 + (y + 0.5 - c) ** 2 > (c - 0.3) ** 2:
                img.transparency_set(x, y, True)
    return img


def fmt_dur(sec, approx=True):
    s = max(int(round(sec)), 1)
    if s < 60:
        return f"{s} s"
    if s < 3600:
        m, s = divmod(s, 60)
        return f"{m} min" + (f" {s} s" if s else "")
    h, m = divmod(int(round(s / 60)), 60)
    return f"{h} h" + (f" {m} min" if m else "")


def fmt_date(ts, hour=True):
    return time.strftime("%d/%m/%Y %H:%M" if hour else "%d/%m/%Y", time.localtime(ts))


def fold(s):
    """Minúsculas e sem acento, para a busca de conversas."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


STATUS_TXT = {"ok": "concluída", "parado": "parada no meio", "erro": "deu erro", "vazio": "nada encontrado",
              "rodando": "em andamento"}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        global SCALE, SKY
        SCALE = self.winfo_fpixels("1i") / 96.0
        init_fonts(self)
        self.title("CL")
        self._icon = tk.PhotoImage(data=ICON_PNG)
        self.iconphoto(True, self._icon)
        h = min(S(1000), self.winfo_screenheight() - S(60))
        self.geometry(f"{S(560)}x{h}")
        self.minsize(S(480), min(S(800), h))
        self.configure(bg=BG)
        self.update_idletasks()
        style_titlebar(self)
        self.after(150, lambda: style_titlebar(self, repaint=True))   # de novo já com a janela na tela
        self.events = queue.Queue()
        self.worker = None
        self.phase = "idle"        # idle → procurando → confirmar → apagando ⇄ pausado → idle
        # abas DMs (1) e Grupos (3): idle → lendo → pronto ⇄ confirmar → fechando → feito
        self.cst = {k: {"phase": "idle", "items": [], "keep": set(), "result": {}, "msg": None} for k in (1, 3)}
        self.closer = None
        self.closing_kind = None
        # aba Servidores
        self.sv = {"guilds": None, "loading": False, "guild": None, "chans": None, "keep": set(),
                   "mode": "all", "lphase": "idle", "msg": None,
                   # modo em massa: mass liga, mkeep = servidores que ficam, bphase idle → confirmar → rodando
                   "mass": False, "mkeep": set(), "bphase": "idle", "bres": {}}
        # aba Mandar: idle → confirmar → mandando → idle
        self.md = {"amigos": None, "loading": False, "pessoa": None, "phase": "idle", "msg": None}
        self.mandador = None
        self.batch = None          # fila de servidores pra limpar e sair (None = sem fila)
        self.batch_cur = None
        self.batch_total = 0
        self.chosen_guild = None   # servidor escolhido para limpar na aba Apagar
        self.total = 0
        self.session = None
        self.history = load_history()
        self.run = None
        self.sel_run = None
        self.del_times = []
        self._last_eta = 0
        self._layout_job = None
        self.screen = None
        self.avatar_img = None
        self.pick = None           # dados da lista de conversas
        self.pick_guild = None     # servidor aberto na lista
        self.chosen = None         # (id, nome) escolhido na lista
        self.num_shown, self.num_target = 0.0, 0
        self.sky = SKY = StarField(self)
        self.sky.pack(fill="both", expand=True)
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._poll)
        self._guardando, self._atalho_cover = False, None
        self.update_pending = None    # versão nova já instalada, esperando a hora de reabrir
        self._update_warned = False
        self._saindo_update = False
        self._veio_de_update = os.environ.pop("CL_ATUALIZADO", None)
        # erro e crash: o mesmo cartão nos 3 apps (nada de caixa do Windows com som)
        self.report_callback_exception = self._erro_tk
        threading.excepthook = self._erro_thread
        self._erro_ultimo = 0
        self._erro_cover = None
        if can_self_update():
            self.after(1000, self._update_tick)    # procura em 1 s, até na tela da key (igual nos 3 apps)
        self.after(33, self._animate)
        self.after(1000, self._pf_tick)
        if self._veio_de_update:
            self.write(f"CL atualizado · Atualizado para a versão {APP_VERSION}.", GREEN)

        # key: sem licença válida neste PC, nada abre (igual ao Mira e ao Otimizador)
        self._lic_loops = False
        if Licenca.carregar_local():
            self._lic_liberado()
        else:
            ks = Licenca.key_salva()
            if ks:
                self.key_field.set(ks)
            self.show("key")
            if ks and len(ks) >= 20:
                self._do_ativar()          # já tinha key salva (passou o limite offline): tenta sozinho

    def _enter(self):
        """Depois do aviso: entra direto com a conta salva, ou mostra o login."""
        saved = load_token()
        self.show("login")
        if saved:
            self.login_msg.config(text="Entrando com a conta salva…", fg=MUTED)
            self.login_btn.set_enabled(False)
            self._login(saved, remember=True, auto=True)

    # ---------- montagem ----------
    def _float(self, widget, group):
        item = self.sky.create_window(0, 0, window=widget, anchor="nw", tags=(group,))
        self.sky.listeners.append(widget)
        return item

    def _link(self, ctext, command, hover=TEXT):
        """Transforma um texto do fundo em link clicável."""
        sky = self.sky

        def enter(_e):
            ctext._base = sky.itemcget(ctext.id, "fill")
            sky.itemconfig(ctext.id, fill=hover)
            sky.config(cursor="hand2")

        def leave(_e):
            sky.itemconfig(ctext.id, fill=getattr(ctext, "_base", MUTED))
            sky.config(cursor="")

        sky.tag_bind(ctext.id, "<Enter>", enter)
        sky.tag_bind(ctext.id, "<Leave>", leave)
        sky.tag_bind(ctext.id, "<Button-1>", lambda e: command())

    def _text_box(self, group, height=2):
        box = Inset(self.sky)
        t = tk.Text(box.body, bg=INSET, fg=MUTED, relief="flat", font=F_MONO, highlightthickness=0, bd=0,
                    wrap="word", padx=S(2), pady=0, state="disabled", height=height, cursor="arrow",
                    selectbackground=ACCENT_DIM, spacing1=S(2), spacing3=S(2))
        t.pack(fill="both", expand=True)
        for c in (TEXT, MUTED, GREEN, YELLOW, RED, FAINT):
            t.tag_config(c, foreground=c)
        return box, t, self._float(box, group)

    def _list_tags(self, t):
        t.config(font=F_BODY, spacing1=0, spacing3=0)
        t.tag_config("name", foreground=TEXT, font=F_LABEL, spacing1=S(6))
        t.tag_config("date", foreground=FAINT, font=F_SMALL)
        t.tag_config("meta", foreground=MUTED, font=F_SMALL, spacing3=S(6))
        t.tag_config("section", foreground=FAINT, font=F_SMALL_B, spacing1=S(10), spacing3=S(2))
        t.tag_config("empty", foreground=FAINT, font=F_BODY, spacing1=S(4))
        t.bind("<Configure>", lambda e: t.config(tabs=(max(S(50), e.width - S(8)), "right")))

    def _row_tags(self, t):
        """Lista em que cada linha é clicável e tem um rótulo à direita (fica / fecha)."""
        self._list_tags(t)
        t.tag_config("keep", foreground=GREEN, font=F_SMALL_B)
        t.tag_config("go", foreground=RED, font=F_SMALL_B)
        t.tag_config("fixed", foreground=FAINT, font=F_SMALL_B)
        t.tag_config("ok", foreground=GREEN, font=F_SMALL, spacing3=S(6))
        t.tag_config("bad", foreground=RED, font=F_SMALL, spacing3=S(6))

    def _rows_begin(self, t):
        y = t.yview()[0]
        t.config(state="normal")
        t.delete("1.0", "end")
        return y

    def _rows_end(self, t, y):
        t.config(state="disabled")
        t.yview_moveto(y)     # trocar uma linha não pode jogar a lista lá pro topo

    def _row(self, t, i, name, right, right_tag, meta, meta_tag="meta", on_click=None):
        tag = f"row{i}"
        t.insert("end", name, ("name", tag))
        t.insert("end", "\t" + right, (right_tag, tag))
        t.insert("end", "\n", ("name", tag))
        t.insert("end", meta + "\n", (meta_tag, tag))
        t.tag_config(tag, lmargin1=S(8), lmargin2=S(8), rmargin=S(8), background=INSET)
        if on_click:
            t.tag_bind(tag, "<Button-1>", lambda e: on_click())
            t.tag_bind(tag, "<Enter>", lambda e: (t.config(cursor="hand2"), t.tag_config(tag, background=FIELD)))
            t.tag_bind(tag, "<Leave>", lambda e: (t.config(cursor="arrow"), t.tag_config(tag, background=INSET)))

    def _build(self):
        sky = self.sky

        def T(text, fill, font, anchor="nw", wrap=False, group="g_all"):
            return CText(sky, text, fill, font, anchor, wrap, tags=("ui", group))

        # comum a todas as telas
        self.t_title = T("CL", TEXT, F_TITLE)
        self.t_sub = T("Apaga só as suas mensagens de uma DM ou canal do Discord.", MUTED, F_BODY)
        self.t_warn = T("Contra os Termos do Discord: use por sua conta e risco.", FAINT, F_SMALL, "sw")
        self.t_credit = T(f"feito por Samufado   v{APP_VERSION}", ACCENT_HOVER, F_SMALL_B, "se")

        # ----- aviso (primeira abertura) -----
        g = "g_consent"
        self.cs_title = T("Antes de usar", TEXT, F_H2, group=g)
        self.cs_text = T("O CL usa o token da sua conta para apagar mensagens por você. Isso é automação de "
                         "conta de usuário, que vai contra os Termos do Discord: a conta pode ser suspensa "
                         "ou banida.\n\n"
                         "O CL só apaga as suas mensagens, nunca as dos outros. O que for apagado não volta.\n\n"
                         "Para reduzir o risco, o app apaga devagar e com um ritmo que varia sozinho. "
                         "Evite limpezas enormes no mesmo dia.", MUTED, F_BODY, wrap=True, group=g)
        self.cs_check = Check(sky, "Entendi o risco e uso por minha conta", False,
                              on_change=lambda v: self.cs_btn.set_enabled(v))
        self.w_cs_check = self._float(self.cs_check, g)
        self.cs_btn = Button(sky, "Continuar", self._accept)
        self.w_cs_btn = self._float(self.cs_btn, g)
        self.cs_btn.set_enabled(False)

        # ----- login -----
        g = "g_login"
        self.lg_title = T("Entrar com sua conta", TEXT, F_H2, group=g)
        self.lg_hint = T("Cole o token uma vez. Com “Lembrar” marcado, ele fica salvo só neste PC, "
                         "criptografado pelo Windows.", MUTED, F_SMALL, wrap=True, group=g)
        self.lg_label = T("Token da conta", TEXT, F_LABEL, group=g)
        self.lg_token = Field(sky, show="•", toggle=True)
        self.w_lg_token = self._float(self.lg_token, g)
        self.lg_token.entry.bind("<Return>", lambda e: self._do_login())
        self.remember = Check(sky, "Lembrar neste PC", True)
        self.w_remember = self._float(self.remember, g)
        self.login_btn = Button(sky, "Entrar", self._do_login)
        self.w_login_btn = self._float(self.login_btn, g)
        self.login_msg = T(" ", MUTED, F_SMALL, wrap=True, group=g)
        self.help_title = T("Como pegar o token", TEXT, F_LABEL, group=g)
        self.help_text = T("1. Abra o Discord no navegador (discord.com/app) e aperte F12.\n"
                           "2. Vá na aba Rede (Network) e clique em qualquer conversa.\n"
                           "3. Escolha uma requisição e procure “authorization” nos cabeçalhos. "
                           "Esse valor é o token.\n\n"
                           "Nunca passe o token pra ninguém: com ele, qualquer pessoa entra na sua conta.",
                           FAINT, F_SMALL, wrap=True, group=g)

        # ----- topo do app: perfil e abas -----
        g = "g_app"
        self.av_bg = sky.create_oval(0, 0, 1, 1, fill=FIELD, outline="", tags=("ui", g))
        self.av_letter = sky.create_text(0, 0, text="", fill=TEXT, font=F_LABEL, tags=("ui", g))
        self.av_img = sky.create_image(0, 0, anchor="nw", tags=("ui", g))
        self.av_ring = sky.create_oval(0, 0, 1, 1, outline=LINE, width=max(1, S(1.5)), tags=("ui", g))
        self.p_name = T("", TEXT, F_LABEL, "ne", group=g)
        self.p_logout = T("Sair da conta", FAINT, F_SMALL, "ne", group=g)
        self._link(self.p_logout, self._logout, hover=RED)
        self.tabs = []
        for key, label in (("main", "Apagar"), ("dms", "DMs"), ("groups", "Grupos"), ("servers", "Servidores"),
                           ("mandar", "Mandar"),
                           ("hist", "Histórico"), ("perfil", "Perfil")):
            tab = T(label, MUTED, F_LABEL, group=g)
            self._link(tab, lambda key=key: self.show(key))
            self.tabs.append((key, tab))
        self.tab_line = sky.create_line(0, 0, 1, 0, fill=ACCENT, width=max(2, S(2)), capstyle="round",
                                        tags=("ui", g))
        self._tab_to = None
        for i, (key, _tab) in enumerate(self.tabs):
            self.bind(f"<Control-Key-{i + 1}>", lambda e, key=key: self.session and self.show(key))

        # ----- apagar -----
        g = "g_main"
        self.l_channel = T("Conversa ou canal", TEXT, F_LABEL, group=g)
        self.channel = Field(sky, placeholder="ID da DM ou do canal")
        self.w_channel = self._float(self.channel, g)
        self.channel.entry.bind("<KeyRelease>", lambda e: self._typed_id())
        self.pick_btn = Button(sky, "Escolher", lambda: self.show("pick"), kind="ghost")
        self.w_pick_btn = self._float(self.pick_btn, g)
        self.h_channel = T("Clique em Escolher para ver suas conversas, ou cole o ID.", FAINT, F_SMALL,
                           wrap=True, group=g)

        self.l_limit = T("Quantidade", TEXT, F_LABEL, group=g)
        self.limit = Field(sky, placeholder="Todas")
        self.w_limit = self._float(self.limit, g)
        self.l_until = T("Até a data", TEXT, F_LABEL, group=g)
        self.until = Field(sky, placeholder="dd/mm/aaaa")
        self.w_until = self._float(self.until, g)
        self.h_filter = T("Apaga das mais novas para as mais antigas e para ao chegar na quantidade ou na "
                          "data. Em branco, apaga tudo.", FAINT, F_SMALL, wrap=True, group=g)

        self.l_texto = T("Só com o texto", TEXT, F_LABEL, group=g)
        self.texto = Field(sky, placeholder="Qualquer texto")
        self.w_texto = self._float(self.texto, g)
        self.l_tipo = T("Tipo", TEXT, F_LABEL, group=g)
        self.tipo, self.tipos = "", []
        for k, nome in TIPOS.items():
            t = T(nome, MUTED, F_SMALL_B, group=g)
            self._link(t, lambda k=k: self._set_tipo(k))
            self.tipos.append((k, t))
        self._set_tipo("")

        self.l_delay = T("Intervalo entre mensagens", TEXT, F_LABEL, group=g)
        self.delay_lbl = T("1,5 s", ACCENT_HOVER, F_VALUE, "ne", group=g)
        self.delay = Slider(sky, 0.8, 5.0, 1.5, 0.1,
                            lambda v: self.delay_lbl.config(text=f"{v:.1f} s".replace(".", ",")))
        self.w_delay = self._float(self.delay, g)
        self.h_delay = T("Varia um pouco a cada mensagem. Mais devagar = menos chance de o Discord desconfiar.",
                         FAINT, F_SMALL, wrap=True, group=g)

        self.main_btn = Button(sky, "Procurar mensagens", self._main_action)
        self.stop_btn = Button(sky, "Parar", self.stop, kind="danger")
        self.w_main_btn = self._float(self.main_btn, g)
        self.w_stop = self._float(self.stop_btn, g)
        self.stop_btn.set_enabled(False)

        self.number = T("0", TEXT, F_BIG, group=g)
        self.status = T("Pronto para começar", MUTED, F_LABEL, "se", group=g)
        self.counter = T("Nenhuma mensagem apagada ainda", MUTED, F_BODY, wrap=True, group=g)
        self.eta = T("", FAINT, F_BODY, "ne", group=g)
        self.bar = Bar(sky)
        self.w_bar = self._float(self.bar, g)

        self.l_log = T("Atividade", MUTED, F_SMALL_B, group=g)
        self.logc, self.log, self.w_log = self._text_box(g)
        self.log.tag_config("time", foreground=FAINT)
        self.write("Escolha a conversa e clique em Procurar mensagens. Nada é apagado antes de você confirmar.",
                   FAINT)

        # ----- escolher conversa -----
        g = "g_pick"
        self.pk_title = T("Escolher conversa", TEXT, F_LABEL, group=g)
        self.pk_back = T("Voltar", MUTED, F_SMALL_B, "ne", group=g)
        self._link(self.pk_back, self._pick_back)
        self.pk_filter = Field(sky, placeholder="Buscar por nome")
        self.w_pk_filter = self._float(self.pk_filter, g)
        self.pk_filter.entry.bind("<KeyRelease>", lambda e: self._render_pick())
        self.pk_listc, self.pk_list, self.w_pk_list = self._text_box(g)
        self._list_tags(self.pk_list)

        # ----- DMs / grupos (as duas abas usam os mesmos widgets) -----
        g = "g_close"
        self.cl_title = T("", TEXT, F_LABEL, group=g)
        self.cl_refresh = T("Atualizar lista", MUTED, F_SMALL_B, "ne", group=g)
        self._link(self.cl_refresh, lambda: self._close_load(self._ckind()))
        self.cl_hint = T("", FAINT, F_SMALL, wrap=True, group=g)
        self.cl_btn = Button(sky, "", self._close_action)
        self.cl_cancel = Button(sky, "Cancelar", self._close_cancel, kind="ghost")
        self.w_cl_btn = self._float(self.cl_btn, g)
        self.w_cl_cancel = self._float(self.cl_cancel, g)
        self.cl_status = T("", MUTED, F_SMALL, wrap=True, group=g)
        self.cl_filter = Field(sky, placeholder="Buscar por nome")
        self.w_cl_filter = self._float(self.cl_filter, g)
        self.cl_filter.entry.bind("<KeyRelease>", lambda e: self._render_close())
        self.cl_all_keep = T("", ACCENT_HOVER, F_SMALL_B, group=g)
        self.cl_all_go = T("", ACCENT_HOVER, F_SMALL_B, group=g)
        self._link(self.cl_all_keep, lambda: self._close_all(True), hover=TEXT)
        self._link(self.cl_all_go, lambda: self._close_all(False), hover=TEXT)
        self.cl_listc, self.cl_list, self.w_cl_list = self._text_box(g)
        self._row_tags(self.cl_list)

        # ----- servidores -----
        g = "g_srv"
        self.sv_title = T("Sair de servidores", TEXT, F_LABEL, group=g)
        self.sv_back = T("Todos os servidores", MUTED, F_SMALL_B, "ne", group=g)
        self._link(self.sv_back, self._srv_back)
        self.sv_mass = T("Vários de uma vez", ACCENT_HOVER, F_SMALL_B, "ne", group=g)
        self._link(self.sv_mass, self._srv_mass, hover=TEXT)
        self.sv_hint = T("", FAINT, F_SMALL, wrap=True, group=g)
        self.sv_modes = {
            "all": Check(sky, "Apagar minhas mensagens do servidor todo", True,
                         on_change=lambda v: self._srv_mode("all")),
            "pick": Check(sky, "Escolher os canais que NÃO vão ser limpos", False,
                          on_change=lambda v: self._srv_mode("pick")),
            "none": Check(sky, "Não apagar nada, só sair", False, on_change=lambda v: self._srv_mode("none")),
        }
        self.w_sv_modes = {k: self._float(c, g) for k, c in self.sv_modes.items()}
        self.sv_leave = Check(sky, "Sair do servidor quando terminar de apagar", True,
                              on_change=lambda v: self._render_srv())
        self.w_sv_leave = self._float(self.sv_leave, g)
        self.sv_btn = Button(sky, "", self._srv_action)
        self.sv_cancel = Button(sky, "Cancelar", self._srv_cancel, kind="ghost")
        self.w_sv_btn = self._float(self.sv_btn, g)
        self.w_sv_cancel = self._float(self.sv_cancel, g)
        self.sv_status = T("", MUTED, F_SMALL, wrap=True, group=g)
        self.sv_filter = Field(sky, placeholder="Buscar por nome")
        self.w_sv_filter = self._float(self.sv_filter, g)
        self.sv_filter.entry.bind("<KeyRelease>", lambda e: self._render_srv())
        self.sv_all_keep = T("Manter todos", ACCENT_HOVER, F_SMALL_B, group=g)
        self.sv_all_go = T("Limpar todos", ACCENT_HOVER, F_SMALL_B, group=g)
        self._link(self.sv_all_keep, lambda: self._srv_all(True), hover=TEXT)
        self._link(self.sv_all_go, lambda: self._srv_all(False), hover=TEXT)
        self.sv_listc, self.sv_list, self.w_sv_list = self._text_box(g)
        self._row_tags(self.sv_list)

        # ----- mandar mensagem repetida -----
        g = "g_mandar"
        self.md_title = T("Mandar a mesma mensagem", TEXT, F_LABEL, group=g)
        self.md_refresh = T("Atualizar lista", MUTED, F_SMALL_B, "ne", group=g)
        self._link(self.md_refresh, self._md_load)
        self.md_hint = T(f"Só pra amigos, até {MANDAR_MAX} vezes seguidas e {MANDAR_DIA} mensagens por dia. É contra "
                         "os Termos do Discord e pode dar ban: use só com quem topa a brincadeira.",
                         FAINT, F_SMALL, wrap=True, group=g)
        self.l_md_texto = T("Mensagem", TEXT, F_LABEL, group=g)
        self.md_texto = Field(sky, placeholder="Escreva a mensagem")
        self.w_md_texto = self._float(self.md_texto, g)
        self.l_md_vezes = T("Vezes", TEXT, F_LABEL, group=g)
        self.md_vezes = Field(sky, placeholder=f"1 a {MANDAR_MAX}")
        self.w_md_vezes = self._float(self.md_vezes, g)
        for campo in (self.md_texto, self.md_vezes):
            campo.entry.bind("<KeyRelease>", lambda e: self._md_mudou())
        self.md_btn = Button(sky, "Mandar", self._md_action)
        self.md_cancel = Button(sky, "Cancelar", self._md_cancel, kind="ghost")
        self.w_md_btn = self._float(self.md_btn, g)
        self.w_md_cancel = self._float(self.md_cancel, g)
        self.md_status = T("", MUTED, F_SMALL, wrap=True, group=g)
        self.md_filter = Field(sky, placeholder="Buscar amigo")
        self.w_md_filter = self._float(self.md_filter, g)
        self.md_filter.entry.bind("<KeyRelease>", lambda e: self._render_md())
        self.md_listc, self.md_list, self.w_md_list = self._text_box(g)
        self._row_tags(self.md_list)

        # ----- histórico -----
        g = "g_hist"
        self.hl_title = T("Limpezas feitas", TEXT, F_LABEL, group=g)
        self.hl_note = T("Salvo criptografado neste PC", FAINT, F_SMALL, "ne", group=g)
        self.hlistc, self.hlist, self.w_hlist = self._text_box(g)
        self._list_tags(self.hlist)
        self.hd_title = T("Mensagens apagadas", TEXT, F_LABEL, group=g)
        self.hd_resume = T("", ACCENT_HOVER, F_SMALL_B, "ne", group=g)
        self._link(self.hd_resume, self._resume_run, hover=TEXT)
        self.hd_sub = T("Escolha uma limpeza acima para ver o que foi apagado.", FAINT, F_SMALL, wrap=True, group=g)
        self.hdetc, self.hdet, self.w_hdet = self._text_box(g)
        self.hdet.tag_config("when", foreground=FAINT)
        self.hdet.tag_config("msg", foreground=TEXT)
        self.hdet.tag_config("att", foreground=ACCENT_HOVER)
        self.open_btn = Button(sky, "Abrir pasta", lambda: os.startfile(APP_DIR) if os.path.isdir(APP_DIR) else None,
                               kind="ghost")
        self.save_btn = Button(sky, "Salvar em .txt", self._save_txt, kind="ghost")
        self.w_save = self._float(self.save_btn, g)
        self.clear_btn = Button(sky, "Limpar histórico", self._clear_history, kind="danger")
        self.w_open = self._float(self.open_btn, g)
        self.w_clear = self._float(self.clear_btn, g)

        # ----- ativar a key (igual nos 3 apps) -----
        g = "g_key"
        self.key_title = T("Ativar o CL", TEXT, F_H2, group=g)
        self.key_hint = T("Cole a key que você recebeu do Samufado.", MUTED, F_SMALL, wrap=True, group=g)
        self.key_field = Field(sky, placeholder=LIC_EXEMPLO)
        self.w_key_field = self._float(self.key_field, g)
        self.key_field.entry.bind("<Return>", lambda e: self._do_ativar())
        self.key_note = T("A key fica presa a este PC na primeira ativação. Não funciona em outro computador.",
                          FAINT, F_SMALL, wrap=True, group=g)
        self.key_msg = T(" ", RED, F_SMALL, wrap=True, group=g)
        self.key_btn = Button(sky, "Ativar", self._do_ativar)
        self.w_key_btn = self._float(self.key_btn, g)

        # ----- perfil (a mesma aba nos 3 apps; o desenho é refeito a cada segundo) -----
        g = "g_perf"
        self.pf_check = Button(sky, "Checar agora", self._pf_checar)
        self.w_pf_check = self._float(self.pf_check, g)
        self._pf_msg = None          # (texto, cor) embaixo do botão
        self._pf_show_key = False

        sky.bind("<Configure>", lambda e: self._relayout(), add="+")

    def _set_tipo(self, k):
        self.tipo = k
        for kk, t in self.tipos:
            t._base = ACCENT_HOVER if kk == k else MUTED      # a cor que volta quando o mouse sai
            t.config(fg=t._base)

    # ---------- telas ----------
    def show(self, screen):
        if screen != "key" and Licenca.atual is None:
            screen = "key"              # sem key válida, só a tela de ativar
        if screen in self.APP_SCREENS and not self.session:
            screen = "login"
        self.screen = screen
        visible = {"consent": {"g_consent"}, "login": {"g_login"}, "main": {"g_app", "g_main"},
                   "hist": {"g_app", "g_hist"}, "pick": {"g_app", "g_pick"}, "dms": {"g_app", "g_close"},
                   "groups": {"g_app", "g_close"}, "servers": {"g_app", "g_srv"}, "mandar": {"g_app", "g_mandar"}, "key": {"g_key"},
                   "perfil": {"g_app", "g_perf"}}[screen]
        for grp in ("g_consent", "g_login", "g_app", "g_main", "g_hist", "g_pick", "g_close", "g_srv", "g_mandar",
                    "g_key",
                    "g_perf"):
            self.sky.itemconfig(grp, state="normal" if grp in visible else "hidden")
        active = "main" if screen == "pick" else screen
        for key, tab in self.tabs:
            tab.config(fg=TEXT if key == active else MUTED)
        if screen == "hist":
            self._render_history()
        if screen == "pick":
            self._open_pick()
        if screen in ("dms", "groups"):
            self.cl_filter.set("")
            k = self._ckind()
            if self.cst[k]["phase"] == "idle":
                self._close_load(k)
            self._render_close()
        if screen == "servers":
            if self.sv["guilds"] is None and not self.sv["loading"]:
                self._srv_load()
            self._render_srv()
        if screen == "mandar":
            if self.md["amigos"] is None and not self.md["loading"]:
                self._md_load()
            self._render_md()
        self._relayout()

    APP_SCREENS = ("main", "hist", "pick", "dms", "groups", "servers", "mandar", "perfil")

    def _relayout(self):
        if self._layout_job is None:
            self._layout_job = self.after_idle(self._do_layout)

    def _do_layout(self):
        self._layout_job = None
        sky = self.sky
        W, H = sky.winfo_width(), sky.winfo_height()
        if W < 10 or not self.screen:
            return
        px, gap, P = S(28), S(14), S(20)
        cw = W - 2 * px
        ix, iw = px + P, cw - 2 * P
        panels = []

        def win(item, x, y, w, h=None):
            sky.coords(item, x, y)
            sky.itemconfig(item, width=w, **({"height": h} if h else {}))

        top0 = S(24)
        y = self.t_title.place(px, top0)
        y = self.t_sub.place(px, y)
        foot = H - S(16)
        self.t_warn.place(px, foot)
        self.t_credit.place(W - px, foot)
        bottom = foot - S(18) - gap

        if self.screen == "consent":
            top = y + S(30)
            y = self.cs_title.place(ix, top + P) + S(10)
            y = self.cs_text.place(ix, y, iw) + S(18)
            win(self.w_cs_check, ix, y, self.cs_check.winfo_reqwidth(), S(26))
            y += S(26) + S(16)
            win(self.w_cs_btn, ix - S(4), y, iw + S(8), S(48))
            y += S(48) + P - S(4)
            panels.append((px, top, px + cw, y, S(16)))
            sky.set_panels(panels)
            return

        if self.screen == "key":
            y += S(30)
            top = y
            y = self.key_title.place(ix, y + P) + S(4)
            y = self.key_hint.place(ix, y, iw) + S(16)
            win(self.w_key_field, ix, y, iw, S(46))
            y = self.key_note.place(ix, y + S(46) + S(8), iw) + S(10)
            y = self.key_msg.place(ix, y, iw) + S(14)
            win(self.w_key_btn, ix - S(4), y, iw + S(8), S(48))
            y += S(48) + P - S(4)
            panels.append((px, top, px + cw, y, S(16)))
            sky.set_panels(panels)
            return

        if self.screen == "login":
            y += S(30)
            top = y
            y = self.lg_title.place(ix, y + P) + S(4)
            y = self.lg_hint.place(ix, y, iw) + S(16)
            y = self.lg_label.place(ix, y) + S(6)
            win(self.w_lg_token, ix, y, iw, S(46))
            y += S(46) + S(12)
            win(self.w_remember, ix, y, self.remember.winfo_reqwidth(), S(26))
            y += S(26) + S(16)
            win(self.w_login_btn, ix - S(4), y, iw + S(8), S(48))
            y = self.login_msg.place(ix, y + S(48) + S(8), iw) + P
            panels.append((px, top, px + cw, y, S(16)))
            top = y + gap
            y = self.help_title.place(ix, top + P) + S(8)
            y = self.help_text.place(ix, y, iw) + P
            panels.append((px, top, px + cw, y, S(16)))
            sky.set_panels(panels)
            return

        # perfil (direita do título)
        av = S(44)
        ax, ay = W - px - av, top0 + S(2)
        sky.coords(self.av_bg, ax, ay, ax + av, ay + av)
        sky.coords(self.av_ring, ax, ay, ax + av, ay + av)
        sky.coords(self.av_letter, ax + av / 2, ay + av / 2)
        sky.coords(self.av_img, ax, ay)
        ny = self.p_name.place(ax - S(12), ay + S(3))
        self.p_logout.place(ax - S(12), ny + S(2))

        # abas (o sublinhado desliza até a aba ativa)
        y += S(18)
        tx, tb = px, y
        for _key, tab in self.tabs:
            tb = tab.place(tx, y)
            tx = sky.bbox(tab.id)[2] + S(20)
        act = dict(self.tabs).get("main" if self.screen == "pick" else self.screen, self.tabs[0][1])
        x1, _y1, x2, _y2 = sky.bbox(act.id)
        self._tab_to = (x1 + S(1), x2 - S(1), tb + S(6))
        if not sky.coords(self.tab_line) or sky.coords(self.tab_line)[2] - sky.coords(self.tab_line)[0] < 2:
            sky.coords(self.tab_line, x1 + S(1), tb + S(6), x2 - S(1), tb + S(6))
        y = tb + S(6) + S(16)

        if self.screen == "main":
            top = y
            y += P
            y = self.l_channel.place(ix, y) + S(6)
            pbw = S(112)
            win(self.w_channel, ix, y, iw - pbw - S(6), S(46))
            win(self.w_pick_btn, ix + iw - pbw - S(2), y - S(1), pbw + S(6), S(48))
            y = self.h_channel.place(ix, y + S(46) + S(5), iw) + S(14)
            half = (iw - S(12)) / 2
            self.l_limit.place(ix, y)
            y = self.l_until.place(ix + half + S(12), y) + S(6)
            win(self.w_limit, ix, y, half, S(46))
            win(self.w_until, ix + half + S(12), y, half, S(46))
            y = self.h_filter.place(ix, y + S(46) + S(5), iw) + S(12)
            self.l_texto.place(ix, y)
            y = self.l_tipo.place(ix + half + S(12), y) + S(6)
            win(self.w_texto, ix, y, half, S(46))
            tx = ix + half + S(12)
            for _k, t in self.tipos:
                t.place(tx, y + S(14))
                tx = sky.bbox(t.id)[2] + S(14)
            y += S(46) + S(14)
            self.delay_lbl.place(ix + iw, y)
            y = self.l_delay.place(ix, y) + S(4)
            win(self.w_delay, ix, y, iw, S(30))
            y = self.h_delay.place(ix, y + S(30) + S(5), iw) + P
            panels.append((px, top, px + cw, y, S(16)))

            y += gap - S(4)
            bw = S(130)
            win(self.w_stop, W - px + S(4) - bw, y, bw, S(48))
            win(self.w_main_btn, px - S(4), y, cw + S(8) - bw - S(6), S(48))
            y += S(48) + gap - S(4)

            top = y
            y = self.number.place(ix, y + P - S(6))
            self.status.place(ix + iw, y - S(10))
            self.eta.place(ix + iw, y)
            y = self.counter.place(ix, y, int(iw * 0.6)) + S(12)
            win(self.w_bar, ix, y, iw, S(10))
            y += S(10) + P
            self.score_box = (px, top, px + cw, y)
            panels.append((px, top, px + cw, y, S(16)))

            top = y + gap
            y = self.l_log.place(px + S(18), top + S(14)) + S(8)
            log_bottom = max(y + S(50), bottom - S(12))
            win(self.w_log, px + S(12), y, cw - S(24), log_bottom - y)
            panels.append((px, top, px + cw, log_bottom + S(12), S(16)))

        elif self.screen in ("dms", "groups"):
            st = self.cst[self._ckind()]
            top = y
            self.cl_refresh.place(ix + iw, y + P + S(2))
            y = self.cl_title.place(ix, y + P) + S(4)
            y = self.cl_hint.place(ix, y, iw) + P
            panels.append((px, top, px + cw, y, S(16)))
            y = self._buttons(y + gap - S(4), self.w_cl_btn, self.w_cl_cancel, st["phase"] == "confirmar",
                              W, px, cw, win) + gap - S(4)
            top = y
            y = self.cl_status.place(ix, y + S(14), iw) + S(10)
            win(self.w_cl_filter, ix, y, iw, S(46))
            y += S(46) + S(10)
            self.cl_all_keep.place(ix, y)
            y = self.cl_all_go.place(sky.bbox(self.cl_all_keep.id)[2] + S(18), y) + S(6)
            list_bottom = max(y + S(80), bottom - S(12))
            win(self.w_cl_list, px + S(12), y, cw - S(24), list_bottom - y)
            panels.append((px, top, px + cw, list_bottom + S(12), S(16)))

        elif self.screen == "servers":
            sv, g = self.sv, self.sv["guild"]
            top = y
            mass = not g and sv["mass"]
            if g:
                self.sv_back.place(ix + iw, y + P + S(2))
            else:
                self.sv_mass.place(ix + iw, y + P + S(2))
            y = self.sv_title.place(ix, y + P) + S(4)
            y = self.sv_hint.place(ix, y, iw) + S(10)
            for k in ("all", "pick", "none"):
                self._vis(self.w_sv_modes[k], g)
                if g:
                    win(self.w_sv_modes[k], ix, y, self.sv_modes[k].winfo_reqwidth(), S(26))
                    y += S(28)
            self._vis(self.w_sv_leave, g and sv["mode"] != "none")
            if g and sv["mode"] != "none":
                win(self.w_sv_leave, ix, y + S(6), self.sv_leave.winfo_reqwidth(), S(26))
                y += S(32)
            y += P - S(10)
            panels.append((px, top, px + cw, y, S(16)))
            self._vis(self.w_sv_btn, g or mass)
            two = (bool(g) and sv["lphase"] == "confirmar") or (mass and sv["bphase"] == "confirmar")
            if g or mass:
                y = self._buttons(y + gap - S(4), self.w_sv_btn, self.w_sv_cancel, two, W, px, cw, win) - S(4)
            else:
                self._vis(self.w_sv_cancel, False)
            top = y + gap
            y = self.sv_status.place(ix, top + S(14), iw) + S(10)
            picking = not g or sv["mode"] == "pick"
            self._vis(self.w_sv_filter, picking)
            if picking:
                win(self.w_sv_filter, ix, y, iw, S(46))
                y += S(46) + S(10)
            links = (bool(g) and sv["mode"] == "pick") or (mass and sv["bphase"] != "rodando")
            for item in (self.sv_all_keep.id, self.sv_all_go.id):
                self._vis(item, links)
            if links:
                self.sv_all_keep.place(ix, y)
                y = self.sv_all_go.place(sky.bbox(self.sv_all_keep.id)[2] + S(18), y) + S(6)
            list_bottom = max(y + S(80), bottom - S(12))
            win(self.w_sv_list, px + S(12), y, cw - S(24), list_bottom - y)
            panels.append((px, top, px + cw, list_bottom + S(12), S(16)))

        elif self.screen == "mandar":
            top = y
            self.md_refresh.place(ix + iw, y + P + S(2))
            y = self.md_title.place(ix, y + P) + S(4)
            y = self.md_hint.place(ix, y, iw) + S(14)
            vw = S(110)
            self.l_md_vezes.place(ix + iw - vw, y)
            y = self.l_md_texto.place(ix, y) + S(6)
            win(self.w_md_texto, ix, y, iw - vw - S(12), S(46))
            win(self.w_md_vezes, ix + iw - vw, y, vw, S(46))
            y += S(46) + P
            panels.append((px, top, px + cw, y, S(16)))
            y = self._buttons(y + gap - S(4), self.w_md_btn, self.w_md_cancel, self.md["phase"] == "confirmar",
                              W, px, cw, win) + gap - S(4)
            top = y
            y = self.md_status.place(ix, y + S(14), iw) + S(10)
            win(self.w_md_filter, ix, y, iw, S(46))
            y += S(46) + S(10)
            list_bottom = max(y + S(80), bottom - S(12))
            win(self.w_md_list, px + S(12), y, cw - S(24), list_bottom - y)
            panels.append((px, top, px + cw, list_bottom + S(12), S(16)))

        elif self.screen == "pick":
            top = y
            self.pk_back.place(ix + iw, y + P + S(2))
            y = self.pk_title.place(ix, y + P) + S(10)
            win(self.w_pk_filter, ix, y, iw, S(46))
            y += S(46) + S(12)
            list_bottom = max(y + S(80), bottom - S(12))
            win(self.w_pk_list, px + S(12), y, cw - S(24), list_bottom - y)
            panels.append((px, top, px + cw, list_bottom + S(12), S(16)))

        elif self.screen == "perfil":
            self._layout_perfil(y, px, cw, ix, iw, P, gap, panels, win)

        else:  # histórico
            by = bottom - S(48) + S(4)
            avail = by - gap - y
            list_h = max(S(130), int(avail * 0.36))
            top = y
            self.hl_note.place(ix + iw, y + P + S(2))
            ya = self.hl_title.place(ix, y + P) + S(8)
            win(self.w_hlist, px + S(12), ya, cw - S(24), list_h)
            yb = ya + list_h + S(12)
            panels.append((px, top, px + cw, yb, S(16)))
            top = yb + gap
            self.hd_resume.place(ix + iw, top + P + S(2))
            y = self.hd_title.place(ix, top + P)
            y = self.hd_sub.place(ix, y + S(2), iw) + S(10)
            det_bottom = max(y + S(60), by - gap - S(12))
            win(self.w_hdet, px + S(12), y, cw - S(24), det_bottom - y)
            panels.append((px, top, px + cw, det_bottom + S(12), S(16)))
            bw = (cw + S(8)) // 3
            for i, w in enumerate((self.w_open, self.w_save, self.w_clear)):
                win(w, px - S(4) + i * bw, by, bw, S(48))

        sky.set_panels(panels)

    def _vis(self, item, on):
        self.sky.itemconfig(item, state="normal" if on else "hidden")

    def _buttons(self, y, w_main, w_cancel, two, W, px, cw, win):
        """Botão principal da largura toda, ou dividido com o Cancelar. Devolve o y de baixo."""
        self._vis(w_cancel, two)
        bw = S(130) if two else 0
        if two:
            win(w_cancel, W - px + S(4) - bw, y, bw, S(48))
        win(w_main, px - S(4), y, cw + S(8) - (bw + S(6) if two else 0), S(48))
        return y + S(48)

    # ---------- animações da interface ----------
    def _animate(self):
        try:
            # placar: o número corre até o valor certo
            if int(round(self.num_shown)) != self.num_target:
                diff = self.num_target - self.num_shown
                step = diff * 0.22
                if abs(step) < 1:
                    step = 1 if diff > 0 else -1
                self.num_shown += step
                if (diff > 0 and self.num_shown > self.num_target) or (diff < 0 and self.num_shown < self.num_target):
                    self.num_shown = self.num_target
                self.number.config(text=str(int(round(self.num_shown))))
            # sublinhado da aba desliza
            if self._tab_to and self.screen in self.APP_SCREENS:
                c = self.sky.coords(self.tab_line)
                if c:
                    tx1, tx2, ty = self._tab_to
                    nx1, nx2 = c[0] + (tx1 - c[0]) * 0.3, c[2] + (tx2 - c[2]) * 0.3
                    if abs(nx1 - tx1) < 0.5 and abs(nx2 - tx2) < 0.5:
                        nx1, nx2 = tx1, tx2
                        self._tab_to = None       # chegou: para de mexer até a próxima troca de aba
                    self.sky.coords(self.tab_line, nx1, ty, nx2, ty)
        except tk.TclError:
            return
        self.after(16, self._animate)

    def set_number(self, n, instant=False):
        self.num_target = int(n)
        if instant:
            self.num_shown = n
            self.number.config(text=str(int(n)))

    def _celebrate(self):
        """Ondas verdes saindo do placar quando a limpeza termina."""
        if self.screen != "main" or not hasattr(self, "score_box"):
            return
        x1, y1, x2, y2 = self.score_box
        bb = self.sky.bbox(self.number.id)
        cx, cy = ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2) if bb else ((x1 + x2) / 2, (y1 + y2) / 2)
        rings = []

        def frame(t=0):
            try:
                for r in rings:
                    self.sky.delete(r)
                rings.clear()
                for k in range(3):
                    p = (t - k * 6) / 26
                    if 0 <= p <= 1:
                        rad = S(18) + p * S(150)
                        col = mix(BG, GREEN, (1 - p) * 0.8)
                        rings.append(self.sky.create_oval(cx - rad, cy - rad, cx + rad, cy + rad, outline=col,
                                                          width=max(1, S(2) * (1 - p) + 1)))
                for r in rings:
                    self.sky.tag_lower(r, "panel")
                if t < 40:
                    self.after(16, frame, t + 1)
            except tk.TclError:
                pass

        frame()

    # ---------- aviso ----------
    def _accept(self):
        try:
            os.makedirs(APP_DIR, exist_ok=True)
            with open(CONSENT_FILE, "w", encoding="utf-8") as f:
                f.write(f"Aceito em {fmt_date(time.time())}\n")
        except OSError:
            pass
        self._enter()

    # ---------- login ----------
    def _do_login(self):
        tok = self.lg_token.get().strip().strip('"')
        if not tok:
            tok = load_token()
            if not tok:
                self.login_msg.config(text="Cole o token da sua conta.", fg=RED)
                return
        self.login_btn.set_enabled(False)
        self.login_msg.config(text="Entrando…", fg=MUTED)
        self._relayout()
        self._login(tok, self.remember.value, auto=False)

    def _login(self, token, remember, auto):
        def work():
            try:
                user = request("GET", "/users/@me", token)
            except DiscordError as e:
                self.events.put(("login_fail", {"text": str(e), "auto": auto}))
                return
            self.events.put(("login_ok", {"user": user, "token": token, "remember": remember}))
            try:
                self.events.put(("avatar", {"b64": fetch_avatar(user, S(44))}))
            except Exception:
                pass
        threading.Thread(target=work, daemon=True).start()

    def _login_ok(self, d):
        user, token = d["user"], d["token"]
        self.session = {"token": token, "user": user}
        self.pick = None
        if d["remember"]:
            try:
                save_token(token)
            except Exception as e:
                self.write(f"Não deu pra salvar o login: {e}", YELLOW)
        else:
            forget_token()
        name = user.get("global_name") or user["username"]
        self.p_name.config(text=name)
        self.sky.itemconfig(self.av_letter, text=name[:1].upper())
        self.sky.itemconfig(self.av_img, image="")
        self.lg_token.set("")
        self.login_btn.set_enabled(True)
        self.login_msg.config(text=" ", fg=MUTED)
        self.write(f"Entrou como {name} (@{user['username']}).", GREEN)
        self.show("main")

    def _login_fail(self, d):
        self.login_btn.set_enabled(True)
        text = d["text"]
        if text == "Token inválido.":
            if d["auto"]:
                forget_token()
                text = "O login salvo expirou (a senha foi trocada ou a sessão saiu). Cole o token de novo."
            else:
                text = "Token inválido. Confira se copiou o valor inteiro do “authorization”."
        elif d["auto"]:
            text += " Clique em Entrar para tentar de novo com a conta salva."
        self.login_msg.config(text=text, fg=RED)
        self.show("login")

    def _logout(self):
        if self.phase != "idle":
            self.write("Pare a limpeza antes de sair da conta.", YELLOW)
            self.show("main")
            return
        if self.closer:
            self.show("dms" if self.closing_kind == 1 else "groups")
            return
        if self.mandador:
            self.show("mandar")
            return
        if self.sv["lphase"] == "saindo" or self.batch is not None:
            self.show("servers")
            return
        for st in self.cst.values():
            st.update(phase="idle", items=[], keep=set(), result={}, msg=None)
        self.sv.update(guilds=None, loading=False, guild=None, chans=None, keep=set(), lphase="idle", msg=None)
        self.md.update(amigos=None, loading=False, pessoa=None, phase="idle", msg=None)
        self.chosen = self.chosen_guild = None
        forget_token()
        self.session = None
        self.pick = None
        self.avatar_img = None
        self.sky.itemconfig(self.av_img, image="")
        self.login_msg.config(text="Você saiu. O token salvo foi apagado deste PC.", fg=MUTED)
        self.show("login")

    # ---------- escolher conversa ----------
    def _typed_id(self):
        if self.chosen and self.channel.get().strip() != self.chosen[0]:
            self.chosen = self.chosen_guild = None
            self.h_channel.config(text="Clique em Escolher para ver suas conversas, ou cole o ID.", fg=FAINT)

    def _open_pick(self):
        self.pick_guild = None
        if self.pick and time.time() - self.pick["at"] < 120:
            self._render_pick()
            return
        self._pick_message("Carregando suas conversas…")
        tok = self.session["token"]

        def work():
            try:
                dms = request("GET", "/users/@me/channels", tok)
                guilds = request("GET", "/users/@me/guilds", tok)
                self.events.put(("pick_data", {"dms": dms, "guilds": guilds}))
            except DiscordError as e:
                self.events.put(("pick_fail", {"text": str(e)}))
        threading.Thread(target=work, daemon=True).start()

    def _open_guild(self, g):
        self.pick_guild = {"guild": g, "channels": None}
        self.pk_filter.set("")
        self._pick_message(f"Carregando os canais de {g['name']}…")
        tok = self.session["token"]

        def work():
            try:
                chans = request("GET", f"/guilds/{g['id']}/channels", tok)
                self.events.put(("pick_channels", {"guild_id": g["id"], "channels": chans}))
            except DiscordError as e:
                self.events.put(("pick_fail", {"text": str(e)}))
        threading.Thread(target=work, daemon=True).start()

    def _pick_back(self):
        if self.pick_guild:
            self.pick_guild = None
            self.pk_filter.set("")
            self._render_pick()
        else:
            self.show("main")

    def _pick_message(self, text):
        t = self.pk_list
        t.config(state="normal")
        t.delete("1.0", "end")
        t.insert("end", text, "empty")
        t.config(state="disabled")

    def _choose(self, cid, name):
        self.chosen, self.chosen_guild = (cid, name), None
        self.channel.set(cid)
        self.h_channel.config(text=f"Escolhida: {name}", fg=ACCENT_HOVER)
        self.show("main")

    def _render_pick(self):
        if self.screen != "pick":
            return
        q = fold(self.pk_filter.get().strip())
        t = self.pk_list
        t.config(state="normal")
        t.delete("1.0", "end")
        n = 0

        def row(i, name, right, meta, on_click):
            tag = f"pk{i}"
            t.insert("end", name, ("name", tag))
            t.insert("end", "\t" + right, ("date", tag))
            t.insert("end", "\n", ("name", tag))
            t.insert("end", meta + "\n", ("meta", tag))
            t.tag_config(tag, lmargin1=S(8), lmargin2=S(8), rmargin=S(8))
            t.tag_bind(tag, "<Button-1>", lambda e: on_click())
            t.tag_bind(tag, "<Enter>", lambda e, tag=tag: (t.config(cursor="hand2"),
                                                            t.tag_config(tag, background=FIELD)))
            t.tag_bind(tag, "<Leave>", lambda e, tag=tag: (t.config(cursor="arrow"),
                                                            t.tag_config(tag, background=INSET)))

        if self.pick_guild:
            g = self.pick_guild["guild"]
            self.pk_title.config(text=g["name"])
            self.pk_back.config(text="Todas as conversas")
            chans = self.pick_guild["channels"]
            if chans is None:
                t.config(state="disabled")
                return
            for c in chans:
                if q and q not in fold(c["name"]):
                    continue
                last = fmt_date(snowflake_ms(c["last_message_id"]) / 1000, hour=False) if c.get("last_message_id") else ""
                row(n, "#" + c["name"], last, c.get("parent", "") or "Canal de texto",
                    lambda c=c: self._choose(c["id"], f"#{c['name']} ({g['name']})"))
                n += 1
        else:
            self.pk_title.config(text="Escolher conversa")
            self.pk_back.config(text="Voltar")
            if not self.pick:
                t.config(state="disabled")
                return
            dms = [d for d in self.pick["dms"] if not q or q in fold(d["label"])]
            guilds = [g for g in self.pick["guilds"] if not q or q in fold(g["name"])]
            if dms:
                t.insert("end", "Mensagens diretas\n", "section")
            for d in dms:
                if d["protected"]:
                    row(n, d["label"], "", "Protegida, não dá pra limpar",
                        lambda: (self._pick_message(PROTECTED_TEXT), self.after(2500, self._render_pick)))
                else:
                    row(n, d["label"], d["last"], d["meta"], lambda d=d: self._choose(d["id"], d["label"]))
                n += 1
            if guilds:
                t.insert("end", "Servidores\n", "section")
            for g in guilds:
                row(n, g["name"], "›", "Ver os canais", lambda g=g: self._open_guild(g))
                n += 1
        if n == 0:
            t.insert("end", "Nada encontrado com esse nome." if q else "Nenhuma conversa.", "empty")
        t.config(state="disabled")

    def _pick_data(self, d):
        dms = []
        for c in d["dms"]:
            if c.get("type") not in (1, 3):
                continue
            names = ", ".join((r.get("global_name") or r.get("username", "?")) for r in c.get("recipients", []))
            label = c.get("name") or names or "Conversa"
            last_id = c.get("last_message_id")
            dms.append({"id": c["id"], "label": label, "protected": is_protected(c),
                        "meta": "Grupo" if c.get("type") == 3 else "@" + ", @".join(
                            r.get("username", "?") for r in c.get("recipients", [])),
                        "last": fmt_date(snowflake_ms(last_id) / 1000, hour=False) if last_id else "",
                        "order": int(last_id or 0)})
        dms.sort(key=lambda x: -x["order"])
        guilds = sorted(d["guilds"], key=lambda g: fold(g.get("name", "")))
        self.pick = {"dms": dms, "guilds": guilds, "at": time.time()}
        self._render_pick()

    def _pick_channels(self, d):
        if not self.pick_guild or self.pick_guild["guild"]["id"] != d["guild_id"]:
            return
        cats = {c["id"]: c["name"] for c in d["channels"] if c.get("type") == 4}
        chans = [dict(c, parent=cats.get(c.get("parent_id"), "")) for c in d["channels"] if c.get("type") in (0, 5)]
        chans.sort(key=lambda c: (cats.get(c.get("parent_id"), ""), c.get("position", 0)))
        self.pick_guild["channels"] = chans
        self._render_pick()

    # ---------- aba Mandar ----------
    def _md_load(self):
        md = self.md
        if md["loading"] or md["phase"] == "mandando":
            return
        md.update(loading=True, amigos=None, pessoa=None, phase="idle", msg=None)
        self._render_md()
        tok = self.session["token"]

        def work():
            try:
                rel = request("GET", "/users/@me/relationships", tok)
                amigos = {str(r["id"]) for r in rel if r.get("type") == 1}
                dms = [c for c in request("GET", "/users/@me/channels", tok) if c.get("type") == 1]
                self.events.put(("md_data", {"tok": tok, "amigos": amigos, "dms": dms}))
            except DiscordError as e:
                self.events.put(("md_data", {"tok": tok, "erro": str(e)}))
            except Exception as e:
                self.events.put(("md_data", {"tok": tok, "erro": f"Erro inesperado: {e}"}))
        threading.Thread(target=work, daemon=True).start()

    def _md_data(self, d):
        if not self.session or d["tok"] != self.session["token"]:
            return                       # a conta trocou enquanto carregava
        md = self.md
        md["loading"], md["amigos"] = False, []
        if d.get("erro"):
            md["msg"] = (f"Não deu pra carregar: {d['erro']}", RED)
        else:
            lista = []
            for c in d["dms"]:
                r = (c.get("recipients") or [{}])[0]
                if str(r.get("id")) in d["amigos"]:
                    lista.append({"id": c["id"], "user": str(r["id"]), "arroba": r.get("username", "?"),
                                  "nome": r.get("global_name") or r.get("username", "?"),
                                  "ordem": int(c.get("last_message_id") or 0)})
            md["amigos"] = sorted(lista, key=lambda a: -a["ordem"])
        self._render_md()

    def _md_mudou(self):
        """Mudou texto, vezes ou pessoa: a confirmação de antes não vale mais."""
        if self.md["phase"] == "confirmar":
            self.md["phase"] = "idle"
        if self.md["phase"] == "idle":
            self.md["msg"] = None
        self._render_md()

    def _md_escolher(self, a):
        if self.md["phase"] != "mandando":
            self.md["pessoa"] = a
            self._md_mudou()

    def _md_cancel(self):
        self._md_mudou()

    def _md_pedido(self):
        """(texto, vezes, erro)"""
        texto, vezes = self.md_texto.get().strip(), self.md_vezes.get().strip()
        if not self.md["pessoa"]:
            return texto, 0, "Escolha um amigo na lista."
        if not texto:
            return texto, 0, "Escreva a mensagem."
        if len(texto) > MANDAR_TEXTO:
            return texto, 0, f"A mensagem pode ter até {MANDAR_TEXTO} letras."
        if not re.fullmatch(r"[0-9]{1,3}", vezes) or not 1 <= int(vezes) <= MANDAR_MAX:
            return texto, 0, f"Em Vezes, coloque um número de 1 a {MANDAR_MAX}."
        if self.phase != "idle" or self.closer or self.batch is not None or self.sv["lphase"] == "saindo":
            return texto, 0, "Espere a limpeza terminar antes de mandar."
        return texto, int(vezes), Mandados.impede(self.md["pessoa"]["user"], int(vezes))

    def _md_action(self):
        md = self.md
        if md["phase"] == "mandando":
            self.mandador.stop_flag.set()
            self.md_btn.set_label("Parando…", "danger", enabled=False)
            return
        texto, vezes, erro = self._md_pedido()
        if erro:
            md.update(phase="idle", msg=(erro, RED))
        elif md["phase"] == "idle":
            md.update(phase="confirmar", msg=(f"Mandar “{texto}” {self._plural(vezes, 'vez', 'vezes')} pra "
                                              f"{md['pessoa']['nome']} (@{md['pessoa']['arroba']})?", YELLOW))
        else:
            md.update(phase="mandando", total=vezes, msg=(f"Mandando… 0 de {vezes}", ACCENT_HOVER))
            self.mandador = Mandador(self.session["token"], md["pessoa"], texto, vezes, self.events)
            self.mandador.start()
        self._render_md()

    def _md_mandou(self, d):
        self.md["msg"] = (f"Mandando… {d['n']} de {self.md['total']}", ACCENT_HOVER)
        self._render_md()

    def _md_fim(self, d):
        n = self._plural(d["n"], "mensagem mandada", "mensagens mandadas")
        if d["erro"]:
            msg = (f"{d['erro']} {n}.", RED)
        elif d["parou"]:
            msg = (f"Parado. {n}.", MUTED)
        else:
            msg = (f"Pronto! {n}.", GREEN)
        self.mandador = None
        self.md.update(phase="idle", msg=msg)
        self._render_md()

    def _render_md(self):
        if self.screen != "mandar":
            return
        md = self.md
        self.md_btn.set_label(*{"idle": ("Mandar", "primary"), "confirmar": ("Confirmar e mandar", "primary"),
                                "mandando": ("Parar", "danger")}[md["phase"]])
        t = self.md_list
        y = self._rows_begin(t)
        q = fold(self.md_filter.get().strip())
        if md["amigos"] is None:
            t.insert("end", "Carregando seus amigos…", "empty")
        else:
            lista = [a for a in md["amigos"] if not q or q in fold(a["nome"]) or q in fold(a["arroba"])]
            for i, a in enumerate(lista):
                on = md["pessoa"] is not None and md["pessoa"]["id"] == a["id"]
                self._row(t, i, a["nome"], "Escolhido" if on else "", "keep", "@" + a["arroba"],
                          on_click=lambda a=a: self._md_escolher(a))
            if not lista:
                t.insert("end", "Nenhum amigo com esse nome." if q else "Nenhum amigo com DM aberta.", "empty")
        self._rows_end(t, y)
        texto, cor = md["msg"] or ("Escolha o amigo na lista. Só aparecem os que têm DM aberta com você.", MUTED)
        self.md_status.config(text=texto, fg=cor)
        self._relayout()

    # ---------- abas DMs e Grupos ----------
    def _ckind(self):
        return 3 if self.screen == "groups" else 1

    @staticmethod
    def _plural(n, one, many):
        return f"{n} {one if n == 1 else many}"

    def _close_load(self, kind):
        st = self.cst[kind]
        if st["phase"] in ("lendo", "fechando") or not self.session:
            return
        st.update(phase="lendo", items=[], keep=set(), result={}, msg=None)
        self._render_close()
        tok = self.session["token"]

        def work():
            try:
                chans = [c for c in request("GET", "/users/@me/channels", tok) or [] if c.get("type") == kind]
                pinned, perr = set(), None
                try:
                    pinned = pinned_dm_ids(tok, chans)
                except Exception as e:
                    perr = str(e)
                self.events.put(("close_plan", {"kind": kind, "chans": chans, "pinned": pinned, "perr": perr}))
            except Exception as e:
                self.events.put(("close_plan", {"kind": kind, "fail": str(e)}))
        threading.Thread(target=work, daemon=True).start()

    def _close_plan(self, d):
        st = self.cst[d["kind"]]
        if st["phase"] != "lendo":
            return
        if d.get("fail"):
            st.update(phase="idle", msg=(f"Não deu pra ler suas conversas: {d['fail']}", RED))
            self._render_close()
            return
        items = []
        for c in d["chans"]:
            names = ", ".join((r.get("global_name") or r.get("username", "?")) for r in c.get("recipients", []))
            last_id = c.get("last_message_id")
            items.append({"id": c["id"], "label": c.get("name") or names or "Conversa",
                          "meta": ("Grupo com " + names if names else "Grupo") if d["kind"] == 3 else
                          "@" + ", @".join(r.get("username", "?") for r in c.get("recipients", [])),
                          "last": fmt_date(snowflake_ms(last_id) / 1000, hour=False) if last_id else "",
                          "order": int(last_id or c["id"]), "protected": is_protected(c),
                          "pinned": c["id"] in d["pinned"]})
        items.sort(key=lambda x: -x["order"])
        st["items"] = items
        st["keep"] = {x["id"] for x in items if x["protected"] or x["pinned"]}
        st["phase"] = "pronto"
        if d["perr"]:
            st["msg"] = (f"Não deu pra ler quais estão fixadas ({d['perr']}). Marque na mão as que ficam.", YELLOW)
        self._render_close()

    def _close_go(self, st):
        return [x for x in st["items"] if x["id"] not in st["keep"]]

    def _close_toggle(self, kind, x):
        st = self.cst[kind]
        if st["phase"] not in ("pronto", "confirmar") or x["protected"]:
            return
        st["keep"] ^= {x["id"]}
        st["phase"], st["msg"] = "pronto", None
        self._render_close()

    def _close_all(self, keep):
        st = self.cst[self._ckind()]
        if st["phase"] not in ("pronto", "confirmar"):
            return
        q = fold(self.cl_filter.get().strip())    # com busca, vale só para o que aparece
        shown = {x["id"] for x in st["items"] if not q or q in fold(x["label"] + " " + x["meta"])}
        if keep:
            st["keep"] |= shown
        else:
            st["keep"] = (st["keep"] - shown) | {x["id"] for x in st["items"] if x["protected"]}
        st["phase"], st["msg"] = "pronto", None
        self._render_close()

    def _close_cancel(self):
        st = self.cst[self._ckind()]
        if st["phase"] == "confirmar":
            st["phase"], st["msg"] = "pronto", None
            self._render_close()

    def _close_action(self):
        if not self.session:
            self.show("login")
            return
        kind = self._ckind()
        st = self.cst[kind]
        if st["phase"] in ("idle", "feito"):
            self._close_load(kind)
        elif st["phase"] == "pronto" and self._close_go(st):
            st["phase"], st["msg"] = "confirmar", None
            self._render_close()
        elif st["phase"] == "confirmar":
            if self.closer:
                other = "as DMs" if self.closing_kind == 1 else "dos grupos"
                st["msg"] = (f"Espere terminar de fechar {other} (ou pare lá) antes de começar aqui.", YELLOW)
                self._render_close()
                return
            go = self._close_go(st)
            st.update(phase="fechando", result={}, msg=None, total=len(go))
            self.closing_kind = kind
            self.closer = Closer(self.session["token"], go, self.events)
            self.closer.start()
            self._render_close()
        elif st["phase"] == "fechando" and self.closer:
            self.closer.stop_flag.set()
            self.cl_btn.set_label("Parando…", "danger", enabled=False)

    def _closed(self, d):
        st = self.cst.get(self.closing_kind)
        if st:
            st["result"][d["id"]] = True if d["ok"] else d.get("text") or "erro"
            self._render_close()

    def _close_done(self, d):
        kind, st = self.closing_kind, self.cst.get(self.closing_kind)
        self.closer, self.closing_kind = None, None
        self.pick = None          # a lista de conversas mudou
        if not st:
            return
        ok = sum(1 for v in st["result"].values() if v is True)
        if kind == 1:
            text = self._plural(ok, "DM fechada", "DMs fechadas")
        else:
            text = f"saiu de {self._plural(ok, 'grupo', 'grupos')}"
        text = ("Parado: " if d["stopped"] else "Pronto: ") + text + "."
        if d["failed"]:
            text += f" {d['failed']} não deu."
        st["phase"] = "feito"
        st["msg"] = (text, YELLOW if d["stopped"] or d["failed"] else GREEN)
        self.write(text.replace(":", " (DMs):" if kind == 1 else " (grupos):", 1), MUTED)
        self._render_close()

    def _render_close(self):
        if self.screen not in ("dms", "groups"):
            return
        kind = self._ckind()
        st, ph = self.cst[kind], self.cst[kind]["phase"]
        dm = kind == 1
        go, keep = self._close_go(st), [x for x in st["items"] if x["id"] in st["keep"]]
        ng = len(go)
        self.cl_title.config(text="Fechar DMs" if dm else "Sair de grupos")
        self.cl_hint.config(text="Clique numa conversa pra escolher se ela fica ou fecha. Não apaga nenhuma "
                                 "mensagem, e uma DM fechada volta sozinha quando alguém te manda mensagem."
                            if dm else
                            "Clique num grupo pra escolher se você fica ou sai. Não apaga mensagens, mas depois "
                            "de sair você só volta se alguém te adicionar de novo.")
        self.cl_all_keep.config(text="Manter todas" if dm else "Ficar em todos")
        self.cl_all_go.config(text="Fechar todas" if dm else "Sair de todos")
        busy = ph in ("lendo", "fechando")
        self.cl_refresh.config(text="" if busy else "Atualizar lista")
        what = self._plural(ng, "DM", "DMs") if dm else self._plural(ng, "grupo", "grupos")
        verb = "Fechar" if dm else "Sair de"
        b = self.cl_btn
        if ph == "idle":
            b.set_label("Carregar a lista", "primary")
        elif ph == "lendo":
            b.set_label("Lendo suas conversas…", "primary", enabled=False)
        elif ph == "pronto":
            b.set_label(f"{verb} {what}" if ng else ("Nenhuma marcada pra fechar" if dm else
                                                    "Nenhum marcado pra sair"), "primary", enabled=bool(ng))
        elif ph == "confirmar":
            b.set_label(f"Confirmar: {verb.lower()} {what}", "danger")
        elif ph == "fechando":
            b.set_label("Parar", "danger")
        else:
            b.set_label("Atualizar lista", "primary")
        if st["msg"]:
            msg, color = st["msg"]
        elif ph == "lendo":
            msg, color = "Lendo suas conversas…", YELLOW
        elif ph == "pronto":
            if dm:
                msg = (f"{self._plural(ng, 'vai fechar', 'vão fechar')}, "
                       f"{self._plural(len(keep), 'fica aberta', 'ficam abertas')}. "
                       "As fixadas já vêm marcadas pra ficar.")
            else:
                msg = f"Você sai de {self._plural(ng, 'grupo', 'grupos')} e fica em {len(keep)}."
            color = MUTED
        elif ph == "confirmar":
            msg, color = ("Confira a lista: as marcadas com Fecha saem da sua lista." if dm else
                          "Confira a lista: você sai dos marcados com Sai."), YELLOW
        elif ph == "fechando":
            msg, color = f"{'Fechando' if dm else 'Saindo'}… {len(st['result'])} de {st.get('total', ng)}", ACCENT_HOVER
        else:
            msg, color = "", MUTED
        self.cl_status.config(text=msg, fg=color)

        t = self.cl_list
        y = self._rows_begin(t)
        q = fold(self.cl_filter.get().strip())
        n = 0
        if ph == "lendo":
            t.insert("end", "Carregando…", "empty")
        for x in st["items"]:
            if q and q not in fold(x["label"] + " " + x["meta"]):
                continue
            meta = x["meta"] + ("  ·  fixada" if x["pinned"] else "")
            res = st["result"].get(x["id"])
            if x["protected"]:
                right, rt, meta = "Protegida", "fixed", "Protegida, sempre fica  ·  " + x["meta"]
            elif x["id"] in st["keep"]:
                right, rt = "Fica", "keep"
            else:
                right, rt = ("Fecha" if dm else "Sai"), "go"
            mt = "meta"
            if res is True:
                right, rt, meta, mt = ("Fechada" if dm else "Saiu"), "keep", ("Fechada" if dm else "Você saiu"), "ok"
            elif res is not None:
                right, rt, meta, mt = "Erro", "go", f"Não deu: {res}", "bad"
            self._row(t, n, x["label"], f"{right}   {x['last']}" if x["last"] else right, rt, meta, mt,
                      on_click=(lambda x=x: self._close_toggle(kind, x)))
            n += 1
        if not n and ph not in ("lendo", "idle"):
            t.insert("end", "Nada encontrado com esse nome." if q else
                     ("Nenhuma DM aberta." if dm else "Você não está em nenhum grupo."), "empty")
        self._rows_end(t, y)
        self._relayout()

    # ---------- aba Servidores ----------
    def _srv_load(self):
        self.sv.update(loading=True, msg=None)
        tok = self.session["token"]

        def work():
            try:
                self.events.put(("srv_data", {"guilds": request("GET", "/users/@me/guilds", tok) or []}))
            except Exception as e:
                self.events.put(("srv_data", {"fail": str(e)}))
        threading.Thread(target=work, daemon=True).start()

    def _srv_data(self, d):
        sv = self.sv
        sv["loading"] = False
        if d.get("fail"):
            sv["msg"] = (f"Não deu pra carregar seus servidores: {d['fail']}", RED)
        else:
            sv["guilds"] = sorted(d["guilds"], key=lambda g: fold(g.get("name", "")))
        self._render_srv()

    def _srv_open(self, g):
        self.sv.update(guild=g, chans=None, keep=set(), lphase="idle", msg=None)
        self.sv_filter.set("")
        self.sv_leave.set(not g.get("owner"))
        self._srv_mode("all")
        tok = self.session["token"]

        def work():
            try:
                chans = request("GET", f"/guilds/{g['id']}/channels", tok) or []
                self.events.put(("srv_chans", {"guild_id": g["id"], "channels": chans}))
            except Exception as e:
                self.events.put(("srv_chans", {"guild_id": g["id"], "fail": str(e)}))
        threading.Thread(target=work, daemon=True).start()

    def _srv_chans(self, d):
        sv = self.sv
        if not sv["guild"] or sv["guild"]["id"] != d["guild_id"]:
            return
        if d.get("fail"):
            sv["chans"] = []
            sv["msg"] = (f"Não deu pra carregar os canais: {d['fail']}", RED)
        else:
            cats = {c["id"]: c for c in d["channels"] if c.get("type") == 4}
            chans = [dict(c, cat=cats.get(c.get("parent_id"), {}).get("name", "")) for c in d["channels"]
                     if c.get("type") in (0, 2, 5, 13, 15, 16)]
            chans.sort(key=lambda c: (cats.get(c.get("parent_id"), {}).get("position", -1),
                                      c.get("type") in (2, 13), c.get("position", 0)))
            sv["chans"] = chans
        self._render_srv()

    def _srv_back(self):
        if self.sv["lphase"] == "saindo":
            return
        self.sv.update(guild=None, chans=None, keep=set(), lphase="idle", msg=None)
        self.sv_filter.set("")
        self._render_srv()

    def _srv_mode(self, mode):
        self.sv["mode"], self.sv["lphase"], self.sv["msg"] = mode, "idle", None
        for k, c in self.sv_modes.items():
            c.set(k == mode)
        self._render_srv()

    def _srv_toggle(self, c):
        self.sv["keep"] ^= {c["id"]}
        self.sv["msg"] = None
        self._render_srv()

    def _srv_all(self, keep):
        if not self.sv["guild"]:
            self._mass_all(keep)
            return
        chans = self.sv["chans"] or []
        q = fold(self.sv_filter.get().strip())
        shown = {c["id"] for c in chans if not q or q in fold(c["name"] + " " + c["cat"])}
        self.sv["keep"] = (self.sv["keep"] | shown) if keep else (self.sv["keep"] - shown)
        self.sv["msg"] = None
        self._render_srv()

    def _srv_cancel(self):
        if not self.sv["guild"]:
            if self.sv["bphase"] == "confirmar":
                self.sv["bphase"] = "idle"
                self._render_srv()
            return
        if self.sv["lphase"] == "confirmar":
            self.sv["lphase"] = "idle"
            self._render_srv()

    def _srv_action(self):
        sv, g = self.sv, self.sv["guild"]
        if not g and sv["mass"] and self.session:
            self._mass_action()
            return
        if not g or not self.session:
            return
        if self.batch is not None:
            sv["msg"] = ("Tem uma limpeza em massa rodando. Espere terminar ou pare ela antes.", YELLOW)
            self._render_srv()
            return
        if sv["mode"] == "none":
            if g.get("owner"):
                sv["msg"] = ("Você é o dono desse servidor: o Discord não deixa o dono sair. "
                             "Passe a posse ou apague o servidor pelo Discord.", RED)
            elif sv["lphase"] == "idle":
                sv["lphase"] = "confirmar"
            elif sv["lphase"] == "confirmar":
                sv["lphase"] = "saindo"
                self._srv_leave(g)
            self._render_srv()
            return
        if self.phase != "idle":
            sv["msg"] = ("Já tem uma limpeza rodando na aba Apagar. Espere terminar ou pare ela antes.", YELLOW)
            self._render_srv()
            return
        if sv["mode"] == "pick" and sv["chans"] is None:
            return
        keep = sorted(sv["keep"]) if sv["mode"] == "pick" else []
        leave = self.sv_leave.value and not g.get("owner")
        self.chosen_guild = {"id": g["id"], "name": g["name"], "keep": keep, "leave": leave}
        self.chosen = (g["id"], g["name"])
        self.channel.set(g["id"])
        self.h_channel.config(text=self._guild_desc(self.chosen_guild), fg=ACCENT_HOVER)
        self.show("main")
        self.start()

    # --- vários servidores de uma vez: limpa e sai de todos, menos os marcados pra ficar ---
    def _srv_mass(self):
        sv = self.sv
        if sv["guild"] or sv["bphase"] == "rodando":
            return
        sv["mass"] = not sv["mass"]
        sv.update(bphase="idle", bres={}, msg=None)
        sv["mkeep"] = {g["id"] for g in sv["guilds"] or [] if g.get("owner")}
        self._render_srv()

    def _mass_go(self):
        return [g for g in self.sv["guilds"] or [] if g["id"] not in self.sv["mkeep"] and not g.get("owner")]

    def _mass_toggle(self, g):
        sv = self.sv
        if sv["bphase"] == "rodando" or g.get("owner"):
            return
        sv["mkeep"] ^= {g["id"]}
        sv.update(bphase="idle", msg=None)
        self._render_srv()

    def _mass_all(self, keep):
        sv = self.sv
        if not sv["mass"] or sv["bphase"] == "rodando":
            return
        q = fold(self.sv_filter.get().strip())
        shown = {g["id"] for g in sv["guilds"] or [] if not q or q in fold(g.get("name", ""))}
        owners = {g["id"] for g in sv["guilds"] or [] if g.get("owner")}
        sv["mkeep"] = (sv["mkeep"] | shown) if keep else ((sv["mkeep"] - shown) | owners)
        sv.update(bphase="idle", msg=None)
        self._render_srv()

    def _mass_action(self):
        sv = self.sv
        if sv["bphase"] == "rodando":
            self.batch = []                 # não pega o próximo
            if self.worker and self.phase != "idle":
                self.stop()
            else:
                self._mass_end(stopped=True)
            return
        go = self._mass_go()
        if not go:
            return
        if self.phase != "idle" or self.closer:
            sv["msg"] = ("Já tem uma limpeza rodando. Espere terminar ou pare ela antes.", YELLOW)
        elif sv["bphase"] == "idle":
            sv.update(bphase="confirmar", msg=None)
        elif sv["bphase"] == "confirmar":
            sv.update(bphase="rodando", bres={}, msg=None)
            self.batch = list(go)
            self.batch_total = len(go)
            self.write(f"Limpeza em massa: {self._plural(len(go), 'servidor', 'servidores')} pra limpar e sair.", TEXT)
            self._mass_next()
            return
        self._render_srv()

    def _mass_next(self):
        if self.batch is None:
            return
        if not self.batch or not self.session:
            self._mass_end(stopped=False)
            return
        g = self.batch.pop(0)
        self.batch_cur = g
        self.sv["bres"][g["id"]] = "limpando"
        self.chosen_guild = {"id": g["id"], "name": g["name"], "keep": [], "leave": True}
        self.chosen = (g["id"], g["name"])
        self.channel.set(g["id"])
        self.limit.set("")          # em massa é sempre tudo: senão não sai do servidor
        self.until.set("")
        self.texto.set("")
        self._set_tipo("")
        self.h_channel.config(text=self._guild_desc(self.chosen_guild), fg=ACCENT_HOVER)
        n = self.batch_total - len(self.batch)
        self.write(f"[{n}/{self.batch_total}] {g['name']}", ACCENT_HOVER)
        self.start()
        self._render_srv()

    def _mass_after(self, g, result):
        """Fim de um servidor da fila: guarda o resultado e vai pro próximo."""
        if self.batch is None or not self.batch_cur or self.batch_cur["id"] != g["id"]:
            return
        self.sv["bres"][g["id"]] = result
        self.batch_cur = None
        self._render_srv()
        self.after(1500, self._mass_next)

    def _mass_end(self, stopped):
        sv = self.sv
        cur = self.batch_cur
        if cur and sv["bres"].get(cur["id"]) == "limpando":
            sv["bres"][cur["id"]] = "parado"
        left = sum(1 for v in sv["bres"].values() if v == "saiu")
        text = ("Parado: " if stopped else "Pronto: ") + f"saiu de {self._plural(left, 'servidor', 'servidores')}."
        bad = sum(1 for v in sv["bres"].values() if v not in ("saiu", "parado"))
        if bad:
            text += f" {bad} não deu (veja na lista)."
        self.batch, self.batch_cur = None, None
        self.pick = None
        sv.update(bphase="idle", msg=(text, YELLOW if stopped or bad else GREEN))
        self.write(text.replace(":", " (em massa):", 1), GREEN if not (stopped or bad) else YELLOW)
        self._render_srv()

    def _guild_desc(self, cg):
        n = len(cg.get("keep") or [])
        text = f"Servidor: {cg['name']}, " + (f"menos {self._plural(n, 'canal', 'canais')}" if n else
                                             "todos os canais")
        return text + (". Sai do servidor no final." if cg.get("leave") else ".")

    def _srv_leave(self, g):
        tok = self.session["token"]

        def work():
            try:
                request("DELETE", f"/users/@me/guilds/{g['id']}", tok, data={"lurking": False})
                self.events.put(("left", {"id": g["id"], "name": g["name"], "ok": True}))
            except Exception as e:
                self.events.put(("left", {"id": g["id"], "name": g["name"], "ok": False, "text": str(e)}))
        threading.Thread(target=work, daemon=True).start()

    def _left(self, d):
        sv = self.sv
        self.pick = None
        if self.batch is not None and self.batch_cur and self.batch_cur["id"] == d["id"]:
            if d["ok"]:
                self.write(f"Você saiu do servidor {d['name']}.", GREEN)
                if sv["guilds"]:
                    sv["guilds"] = [g for g in sv["guilds"] if g["id"] != d["id"]]
                sv["bres"][d["id"]] = "saiu"
                self.sv["mkeep"].discard(d["id"])
            else:
                self.write(f"Não deu pra sair do servidor {d['name']}: {d.get('text')}", RED)
            sv["lphase"] = "idle"
            self._mass_after(self.batch_cur, "saiu" if d["ok"] else f"Limpou, mas não saiu: {d.get('text')}")
            return
        here = sv["guild"] and sv["guild"]["id"] == d["id"]
        if d["ok"]:
            text = f"Você saiu do servidor {d['name']}."
            self.write(text, GREEN)
            if sv["guilds"]:
                sv["guilds"] = [g for g in sv["guilds"] if g["id"] != d["id"]]
            if here:
                sv.update(guild=None, chans=None, keep=set())
                self.sv_filter.set("")
            sv.update(lphase="idle", msg=(text, GREEN))
        else:
            text = f"Não deu pra sair do servidor {d['name']}: {d.get('text')}"
            self.write(text, RED)
            sv.update(lphase="idle", msg=(text, RED))
        self._render_srv()

    def _render_srv(self):
        if self.screen != "servers":
            return
        sv, g = self.sv, self.sv["guild"]
        mode = sv["mode"]
        t = self.sv_list
        y = self._rows_begin(t)
        q = fold(self.sv_filter.get().strip())
        msg = color = None
        mass = not g and sv["mass"]
        self.sv_mass.config(text="" if g or sv["bphase"] == "rodando" else
                            ("Um por vez" if mass else "Vários de uma vez"))
        self.sv_all_keep.config(text="Ficar em todos" if mass else "Manter todos")
        self.sv_all_go.config(text="Sair de todos" if mass else "Limpar todos")
        if mass:
            self._render_mass(t, q)
            msg, color = self._mass_status()
        elif not g:
            self.sv_title.config(text="Sair de servidores")
            self.sv_hint.config(text="Escolha o servidor. Lá dentro dá pra apagar suas mensagens do servidor todo "
                                     "(ou deixar de fora os canais que você marcar) e depois sair.")
            self.sv_back.config(text="")
            if sv["loading"] or sv["guilds"] is None:
                t.insert("end", "Carregando seus servidores…" if sv["loading"] else "", "empty")
            else:
                n = 0
                for gg in sv["guilds"]:
                    if q and q not in fold(gg.get("name", "")):
                        continue
                    self._row(t, n, gg["name"], "›", "date", "Você é o dono" if gg.get("owner") else "Abrir",
                              on_click=lambda gg=gg: self._srv_open(gg))
                    n += 1
                if not n:
                    t.insert("end", "Nada encontrado com esse nome." if q else "Você não está em nenhum servidor.",
                             "empty")
                msg, color = f"Você está em {self._plural(len(sv['guilds']), 'servidor', 'servidores')}.", MUTED
        else:
            self.sv_title.config(text=g["name"])
            self.sv_back.config(text="" if sv["lphase"] == "saindo" else "Todos os servidores")
            self.sv_hint.config(text="Você é o dono: dá pra apagar suas mensagens, mas o Discord não deixa o dono "
                                     "sair do servidor." if g.get("owner") else
                                "A limpeza roda na aba Apagar, com prévia e confirmação, do jeito de sempre. "
                                "Só sai do servidor se apagar tudo até o fim.")
            chans = sv["chans"]
            keep = sv["keep"]
            leave = self.sv_leave.value and not g.get("owner")
            if mode == "none":
                if sv["lphase"] == "confirmar":
                    self.sv_btn.set_label(f"Confirmar: sair de {g['name'][:28]}", "danger")
                    msg, color = "Nenhuma mensagem vai ser apagada. Depois de sair, só volta com convite.", YELLOW
                elif sv["lphase"] == "saindo":
                    self.sv_btn.set_label("Saindo…", "danger", enabled=False)
                else:
                    self.sv_btn.set_label("Sair do servidor", "danger", enabled=not g.get("owner"))
                    msg, color = "Suas mensagens continuam lá. Só sai do servidor.", MUTED
                t.insert("end", "Nada é apagado nesse modo.", "empty")
            else:
                busy = self.phase != "idle"
                ids = {c["id"] for c in chans or []}
                go_n = len(ids - keep)
                if mode == "pick":
                    label = (f"Apagar em {self._plural(go_n, 'canal', 'canais')}" if chans is not None
                             else "Carregando os canais…")
                else:
                    label = "Apagar minhas mensagens"
                self.sv_btn.set_label(label + (" e sair" if leave else ""), "primary",
                                      enabled=not busy and (mode == "all" or go_n > 0))
                if busy:
                    msg, color = "Tem uma limpeza rodando na aba Apagar. Espere terminar.", YELLOW
                elif mode == "all":
                    msg, color = ("Apaga as suas mensagens de todos os canais e tópicos do servidor. "
                                  "Você vê quantas são antes de confirmar."), MUTED
                elif chans is not None:
                    msg, color = (f"Clique num canal pra deixar ele de fora. "
                                  f"{self._plural(len(keep & ids), 'fica', 'ficam')} de fora, "
                                  f"{self._plural(go_n, 'vai ser limpo', 'vão ser limpos')}."), MUTED
                if mode == "all":
                    t.insert("end", "Todos os canais vão ser limpos. Para deixar algum de fora, marque "
                                    "“Escolher os canais que NÃO vão ser limpos”.", "empty")
                elif chans is None:
                    t.insert("end", "Carregando os canais…", "empty")
                else:
                    n, cat = 0, None
                    for c in chans:
                        if q and q not in fold(c["name"] + " " + c["cat"]):
                            continue
                        if c["cat"] != cat:
                            cat = c["cat"]
                            t.insert("end", (cat or "Sem categoria") + "\n", "section")
                        kept = c["id"] in keep
                        voice = c.get("type") in (2, 13)
                        self._row(t, n, ("🔊 " if voice else "#") + c["name"], "Fica" if kept else "Limpa",
                                  "keep" if kept else "go",
                                  "Fica de fora, nada é apagado aqui" if kept else "Suas mensagens aqui vão ser apagadas",
                                  on_click=lambda c=c: self._srv_toggle(c))
                        n += 1
                    if not n:
                        t.insert("end", "Nada encontrado com esse nome." if q else "Nenhum canal.", "empty")
        if sv["msg"]:
            msg, color = sv["msg"]
        self.sv_status.config(text=msg or "", fg=color or MUTED)
        self._rows_end(t, y)
        self._relayout()

    def _mass_status(self):
        sv = self.sv
        go = self._mass_go()
        ng, nk = len(go), len(sv["guilds"] or []) - len(go)
        b = self.sv_btn
        what = self._plural(ng, "servidor", "servidores")
        if sv["bphase"] == "rodando":
            b.set_label("Parar", "danger")
            done = self.batch_total - len(self.batch or []) - (1 if self.batch_cur else 0)
            cur = self.batch_cur["name"] if self.batch_cur else "…"
            return (f"Servidor {min(done + 1, self.batch_total)} de {self.batch_total}: {cur}. "
                    "O andamento aparece na aba Apagar."), ACCENT_HOVER
        if sv["bphase"] == "confirmar":
            b.set_label(f"Confirmar: limpar e sair de {what}", "danger")
            return ("Em cada um, TODAS as suas mensagens são apagadas e depois você sai, sem perguntar de novo. "
                    "Não dá pra desfazer, e muita mensagem num dia aumenta o risco de ban."), YELLOW
        b.set_label(f"Limpar e sair de {what}" if ng else "Nenhum marcado pra sair", "danger" if ng else "primary",
                    enabled=bool(ng) and sv["guilds"] is not None)
        if sv["guilds"] is None:
            return "Carregando seus servidores…", YELLOW
        return f"Você sai de {what} e fica em {nk}.", MUTED

    def _render_mass(self, t, q):
        sv = self.sv
        self.sv_title.config(text="Limpar e sair de vários")
        self.sv_hint.config(text="Todos começam marcados pra sair. Clique nos que FICAM. Nos outros, o CL apaga "
                                 "todas as suas mensagens e sai, um servidor de cada vez.")
        self.sv_back.config(text="")
        if sv["loading"] or sv["guilds"] is None:
            t.insert("end", "Carregando seus servidores…", "empty")
            return
        n = 0
        for gg in sv["guilds"]:
            if q and q not in fold(gg.get("name", "")):
                continue
            res = sv["bres"].get(gg["id"])
            mt = "meta"
            if gg.get("owner"):
                right, rt, meta = "Dono", "fixed", "Você é o dono: o Discord não deixa sair, fica"
            elif gg["id"] in sv["mkeep"]:
                right, rt, meta = "Fica", "keep", "Nada muda aqui"
            else:
                right, rt, meta = "Sai", "go", "Apaga suas mensagens e sai"
            if res == "limpando":
                right, rt, meta = "Limpando…", "fixed", "Apagando suas mensagens agora"
            elif res == "parado":
                right, rt, meta, mt = "Parado", "fixed", "Parou no meio, não saiu", "bad"
            elif res and res != "saiu":
                right, rt, meta, mt = "Erro", "go", res, "bad"
            self._row(t, n, gg["name"], right, rt, meta, mt, on_click=lambda gg=gg: self._mass_toggle(gg))
            n += 1
        if not n:
            t.insert("end", "Nada encontrado com esse nome." if q else "Você não está em nenhum servidor.", "empty")

    # ---------- histórico ----------
    def _summary(self, r):
        parts = [f"{r.get('deleted', 0)} apagadas"]
        if r.get("finished"):
            parts.append(f"levou {fmt_dur(r['finished'] - r['started'], approx=False)}")
        if r.get("limit"):
            parts.append(f"limite de {r['limit']}")
        if r.get("until"):
            parts.append(f"até {r['until']}")
        if filtro_txt(r.get("texto"), r.get("tem")):
            parts.append(filtro_txt(r.get("texto"), r.get("tem")))
        if r.get("status") != "ok":
            parts.append(STATUS_TXT.get(r.get("status"), r.get("status", "")))
        return ", ".join(parts)

    def _render_history(self):
        t = self.hlist
        t.config(state="normal")
        t.delete("1.0", "end")
        runs = self.history["runs"]
        if not runs:
            t.insert("end", "Nada apagado ainda. Cada limpeza aparece aqui, com as mensagens que foram apagadas.",
                     "empty")
        for i in reversed(range(len(runs))):
            r = runs[i]
            tag = f"run{i}"
            t.insert("end", r.get("name") or r.get("channel_id", "?"), ("name", tag))
            t.insert("end", "\t" + fmt_date(r["started"]), ("date", tag))
            t.insert("end", "\n", ("name", tag))
            t.insert("end", self._summary(r) + "\n", ("meta", tag))
            t.tag_config(tag, background=FIELD if i == self.sel_run else INSET, lmargin1=S(8), lmargin2=S(8),
                         rmargin=S(8))
            t.tag_bind(tag, "<Button-1>", lambda e, i=i: self._select_run(i))
            t.tag_bind(tag, "<Enter>", lambda e: t.config(cursor="hand2"))
            t.tag_bind(tag, "<Leave>", lambda e: t.config(cursor="arrow"))
        t.config(state="disabled")
        if self.sel_run is not None and self.sel_run < len(runs):
            self._render_detail(runs[self.sel_run])
        else:
            self.sel_run = None
            self.hd_title.config(text="Mensagens apagadas")
            self.hd_resume.config(text="")
            self.hd_sub.config(text="Escolha uma limpeza acima para ver o que foi apagado.", fg=FAINT)
            self.hdet.config(state="normal")
            self.hdet.delete("1.0", "end")
            self.hdet.config(state="disabled")

    def _select_run(self, i):
        self.sel_run = i
        self._render_history()
        self._relayout()

    def _render_detail(self, r):
        acc = f", conta {r['account']}" if r.get("account") else ""
        self.hd_title.config(text=r.get("name") or "Conversa")
        can_resume = r.get("status") == "parado" and r is not self.run
        self.hd_resume.config(text="Continuar esta limpeza" if can_resume else "")
        self.hd_sub.config(text=f"{r.get('kind') or 'Conversa'} {r.get('channel_id')}{acc}. "
                                f"{fmt_date(r['started'])}: {self._summary(r)}.", fg=FAINT)
        d = self.hdet
        d.config(state="normal")
        d.delete("1.0", "end")
        msgs = r.get("messages") or []
        if not msgs:
            d.insert("end", "Nenhuma mensagem foi apagada nessa limpeza.", FAINT)
        for m in msgs:
            d.insert("end", fmt_date(m["sent"] / 1000) + "  ", "when")
            d.insert("end", (m.get("content") or "").strip() or "", "msg")
            if m.get("attachments"):
                n = m["attachments"]
                d.insert("end", f"  [{n} anexo{'s' if n > 1 else ''}]", "att")
            d.insert("end", "\n")
        d.config(state="disabled")

    def _resume_run(self):
        if self.sel_run is None or self.phase != "idle":
            return
        r = self.history["runs"][self.sel_run]
        if r.get("status") != "parado":
            return
        self.chosen = (r["channel_id"], r.get("name") or r["channel_id"])
        self.channel.set(r["channel_id"])
        if r.get("guild"):
            self.chosen_guild = {"id": r["channel_id"], "name": self.chosen[1], "keep": r.get("keep") or [],
                                 "leave": bool(r.get("leave"))}
            self.h_channel.config(text=self._guild_desc(self.chosen_guild), fg=ACCENT_HOVER)
        else:
            self.chosen_guild = None
            self.h_channel.config(text=f"Escolhida: {self.chosen[1]}", fg=ACCENT_HOVER)
        left = (r["limit"] - r.get("deleted", 0)) if r.get("limit") else None
        self.limit.set(str(left) if left and left > 0 else "")
        self.until.set(r.get("until") or "")
        self.texto.set(r.get("texto") or "")
        self._set_tipo(r.get("tem") or "")
        self.show("main")
        self.write("Pronto para continuar de onde parou: as mensagens já apagadas não aparecem de novo. "
                   "Clique em Procurar mensagens.", TEXT)

    def _save_txt(self):
        """Salva a limpeza escolhida num .txt. O arquivo sai sem criptografia: é a pessoa que escolhe onde fica."""
        if self.sel_run is None or self.sel_run >= len(self.history["runs"]):
            self.hd_sub.config(text="Escolha uma limpeza na lista de cima antes de salvar.", fg=YELLOW)
            return
        r = self.history["runs"][self.sel_run]
        nome = re.sub(r'[\\/:*?"<>|\s]+', " ", r.get("name") or "conversa").strip() or "conversa"
        arq = filedialog.asksaveasfilename(parent=self, title="Salvar mensagens apagadas", defaultextension=".txt",
                                           initialfile=f"CL {nome} {time.strftime('%d-%m-%Y', time.localtime(r['started']))}.txt",
                                           filetypes=[("Texto", "*.txt")])
        if not arq:
            return
        try:
            with open(arq, "w", encoding="utf-8-sig") as f:
                f.write(self._run_txt(r))
        except OSError as e:
            self.hd_sub.config(text=f"Não deu pra salvar: {e}", fg=RED)
            return
        self.hd_sub.config(text="Salvo. Esse arquivo não é criptografado: quem abrir consegue ler.", fg=GREEN)
        self._relayout()

    def _run_txt(self, r):
        linhas = [r.get("name") or "Conversa", f"{r.get('kind') or 'Conversa'} {r.get('channel_id')}",
                  f"{fmt_date(r['started'])}: {self._summary(r)}", ""]
        for m in r.get("messages") or []:
            n = m.get("attachments") or 0
            linhas.append(f"{fmt_date(m['sent'] / 1000)}  {(m.get('content') or '').strip()}"
                          + (f"  [{n} anexo{'s' if n > 1 else ''}]" if n else ""))
        return "\n".join(linhas) + "\n"

    def _clear_history(self):
        if self.phase != "idle":
            self.write("Espere a limpeza terminar para limpar o histórico.", YELLOW)
            return
        if not self.history["runs"]:
            return
        if messagebox.askyesno("Limpar histórico", "Apagar todo o histórico salvo neste PC?\n\n"
                                                   "Isso não mexe em nada no Discord.", parent=self):
            self.history = {"runs": []}
            self.sel_run = None
            save_history(self.history)
            self._render_history()

    def _save_run(self):
        try:
            save_history(self.history)
        except Exception as e:
            self.write(f"Não deu pra salvar o histórico: {e}", YELLOW)

    # ---------- apagar ----------
    def write(self, text, color=MUTED):
        self.log.config(state="normal")
        self.log.insert("end", time.strftime("%H:%M:%S") + "  ", "time")
        self.log.insert("end", text + "\n", color)
        self.log.see("end")
        self.log.config(state="disabled")

    def set_status(self, text, color=MUTED):
        self.status.config(text=text, fg=color)

    def _set_phase(self, phase):
        self.phase = phase
        b, s = self.main_btn, self.stop_btn
        if phase == "idle":
            b.set_label("Procurar mensagens", "primary")
            s.set_label("Parar", enabled=False)
        elif phase == "procurando":
            b.set_label("Procurando…", "primary", enabled=False)
            s.set_label("Cancelar")
        elif phase == "confirmar":
            b.set_label("Confirmar e apagar", "primary")
            s.set_label("Cancelar")
        elif phase == "apagando":
            b.set_label("Pausar", "ghost")
            s.set_label("Parar")
        elif phase == "pausado":
            b.set_label("Continuar", "primary")
            s.set_label("Parar")

    def _main_action(self):
        if self.phase == "idle":
            self.start()
        elif self.phase == "confirmar" and self.worker:
            self.worker.confirm.set()
            self.t_start = time.time()
            self.del_times = []
            self.set_number(0, instant=True)
            self.counter.config(text=f"de {self.total} apagadas" if self.total else "apagadas")
            self.set_status("Apagando…", ACCENT_HOVER)
            self._set_phase("apagando")
        elif self.phase == "apagando" and self.worker:
            self.worker.paused.set()
            self.set_status("Pausado", YELLOW)
            self.write("Pausado. Clique em Continuar quando quiser.", YELLOW)
            self._set_phase("pausado")
        elif self.phase == "pausado" and self.worker:
            self.worker.paused.clear()
            self.del_times = []
            self.set_status("Apagando…", ACCENT_HOVER)
            self.write("Continuando.", TEXT)
            self._set_phase("apagando")

    def start(self):
        if not self.session:
            self.show("login")
            return
        ch = self.channel.get().strip()
        if not ch:
            self.write("Escolha uma conversa ou cole o ID.", RED)
            return
        if not ch.isdigit():
            self.write("O ID tem que ser só números.", RED)
            return
        limit_s, until_s = self.limit.get().strip(), self.until.get().strip()
        limit = until_ms = None
        if limit_s:
            if not limit_s.isdigit() or int(limit_s) == 0:
                self.write("A quantidade tem que ser um número maior que zero.", RED)
                return
            limit = int(limit_s)
        if until_s:
            st = None
            for fmt in ("%d/%m/%Y", "%d/%m/%y", "%d-%m-%Y", "%d.%m.%Y"):
                try:
                    st = time.strptime(until_s, fmt)
                    break
                except ValueError:
                    pass
            if not st:
                self.write("Escreva a data assim: 25/12/2025.", RED)
                return
            until_ms = time.mktime(st) * 1000
            if until_ms > time.time() * 1000:
                self.write("A data tem que ser de hoje para trás.", RED)
                return
            until_s = time.strftime("%d/%m/%Y", st)
        texto, tem = self.texto.get().strip(), self.tipo

        self.total = 0
        self.del_times = []
        self.t_start = time.time()
        self.bar.set(0, instant=True)
        self.set_number(0, instant=True)
        self.number.config(fg=TEXT)
        self.counter.config(text="Procurando suas mensagens…")
        self.eta.config(text="")
        self.set_status("Procurando…", YELLOW)
        self._set_phase("procurando")
        user = self.session["user"]
        cg = self.chosen_guild if self.chosen_guild and self.chosen_guild["id"] == ch else None
        self.run = {"started": time.time(), "finished": None, "channel_id": ch,
                    "name": self.chosen[1] if self.chosen and self.chosen[0] == ch else ch, "kind": "",
                    "account": f"@{user['username']}", "limit": limit, "until": until_s or None, "texto": texto, "tem": tem,
                    "deleted": 0, "skipped": 0, "status": "rodando", "messages": []}
        self.delay_used = self.delay.value
        if cg:
            self.run.update(guild=True, kind="Servidor", keep=list(cg["keep"]), leave=cg["leave"])
            self.worker = GuildWorker(self.session["token"], ch, cg["name"], cg["keep"], self.delay.value,
                                      self.events, limit, until_ms, texto, tem)
        else:
            self.worker = Worker(self.session["token"], ch, self.delay.value, self.events, limit, until_ms, texto, tem)
        self.worker.start()

    def stop(self):
        if self.worker:
            self.worker.paused.clear()
            self.worker.stop_flag.set()
            self.set_status("Parando…", YELLOW)
            self.stop_btn.set_enabled(False)
            self.main_btn.set_enabled(False)

    def _per_msg(self):
        if len(self.del_times) >= 3:
            return (self.del_times[-1] - self.del_times[0]) / (len(self.del_times) - 1)
        return self.delay_used * 1.12 + 0.35 + 30 / 52

    def _update_eta(self):
        self._last_eta = time.time()
        if self.phase != "apagando":
            return
        n = self.run["deleted"] if self.run else 0
        brk = getattr(self, "break_end", 0) - time.time()
        if brk > 0:
            self.eta.config(text=f"volta em {fmt_dur(brk)}")
            return
        if self.total:
            left = (self.total - n) * self._per_msg()
            if self.del_times:  # conta os segundos desde a última apagada, pra descer de 1 em 1
                left -= time.time() - self.del_times[-1]
            self.eta.config(text="" if n >= self.total else f"faltam {fmt_dur(max(left, 1))}")
        else:
            self.eta.config(text=f"rodando há {fmt_dur(time.time() - self.t_start, approx=False)}")

    def _deleted_today(self):
        start = time.mktime(time.localtime()[:3] + (0, 0, 0, 0, 0, -1))
        return sum(r.get("deleted", 0) for r in self.history.get("runs", [])
                   if r.get("started", 0) >= start and r is not self.run)

    def _on_break(self, secs):
        self.break_end = time.time() + secs if secs else 0
        if self.phase != "apagando":
            return
        self.set_status("Respirando…" if secs else "Apagando…", MUTED if secs else ACCENT_HOVER)
        self._update_eta()

    def _preview(self, d):
        self._set_phase("confirmar")
        name = d.get("name") or (self.run["name"] if self.run else "")
        if d["fast"]:
            count = d["count"]
            self.set_number(count)
            if d.get("oldest") and d.get("newest"):
                when = f"de {fmt_date(d['oldest'] / 1000, False)} a {fmt_date(d['newest'] / 1000, False)}"
            elif d.get("newest"):
                when = f"as mais recentes, a última de {fmt_date(d['newest'] / 1000, False)}"
            else:
                when = ""
            short = name if len(name) <= 30 else name[:29] + "…"
            self.counter.config(text=f"para apagar em {short}")
            self.eta.config(text=f"vai levar uns {fmt_dur(count * self._per_msg())}")
            extra = f" (de {d['total']} no total)" if d.get("total") and d["total"] != count else ""
            today = self._deleted_today()
            if today + count > DAILY_SAFE:
                self.write(f"Atenção: com essa limpeza você passa de {DAILY_SAFE} mensagens apagadas hoje "
                           f"({today} já foram). Muita coisa num dia só aumenta o risco de o Discord "
                           "travar a conta. Dá pra usar Quantidade para dividir em vários dias.", YELLOW)
            filtro = filtro_txt(self.run.get("texto"), self.run.get("tem")) if self.run else ""
            self.write(f"Prévia: {'até ' if filtro else ''}{count} mensagens suas{extra} em {name}"
                       + (f", {filtro}" if filtro else "") + (f", {when}." if when else ".")
                       + " Confira e clique em Confirmar e apagar.", TEXT)
        else:
            self.set_number(0, instant=True)
            self.counter.config(text=f"em {name}: a contagem só sai lendo o canal inteiro")
            self.eta.config(text="")
            self.write("A busca rápida não funciona nessa conversa. Se confirmar, o CL lê o canal inteiro e "
                       "apaga as suas mensagens enquanto acha.", YELLOW)
        self.set_status("Confirme para apagar", YELLOW)

    def finish(self, text, color, kind, complete=False):
        self._set_phase("idle")
        r = self.run
        if self.update_pending:
            self.after(300, lambda: self.write(
                f"Reabrindo em 10 s na versão {self.update_pending['versao']}…", GREEN))
            self.after(10000, self._restart)
        label = {"ok": "Concluído", "vazio": "Nada pra apagar", "parado": "Parado", "cancelado": "Cancelado"}
        self.set_status(label.get(kind, "Erro"), YELLOW if kind in ("parado", "cancelado") else color)
        n = self.run["deleted"] if self.run else 0
        self.set_number(n)
        if kind == "ok":
            self.bar.set(1, GREEN)
            self.number.config(fg=GREEN)
            self._celebrate()
        self.write(text, color)
        if kind in ("vazio", "cancelado", "erro") or not n:
            self.counter.config(text=text)
        self.eta.config(text=f"levou {fmt_dur(time.time() - self.t_start, approx=False)}"
                        if kind in ("ok", "parado") else "")
        if self.run:
            self.run["finished"] = time.time()
            self.run["status"] = kind
            # tentativas em que nada foi apagado (erro, cancelada, vazia) não entram no histórico
            if n or kind == "ok":
                if self.run not in self.history["runs"]:
                    self.history["runs"].append(self.run)
                self._save_run()
            elif self.run in self.history["runs"]:
                self.history["runs"].remove(self.run)
                self._save_run()
            self.run = None
        if self.screen == "hist":
            self._render_history()
        if r and r.get("guild") and r.get("leave"):     # limpeza de servidor que pediu pra sair no final
            g = {"id": r["channel_id"], "name": r.get("name") or r["channel_id"]}
            if complete and self.session and not (r.get("texto") or r.get("tem")):
                self.write(f"A limpeza do servidor terminou. Saindo de {g['name']}…", MUTED)
                self.sv["lphase"] = "saindo"
                self._srv_leave(g)
            elif self.batch is not None:
                pass
            elif kind not in ("cancelado", "erro"):
                self.write("Não saí do servidor porque a limpeza não apagou tudo (parou, bateu na Quantidade ou tinha filtro). "
                           "Quando apagar tudo, dá pra sair pela aba Servidores.", YELLOW)
        if self.batch is not None and r and r.get("guild") and self.batch_cur \
                and self.batch_cur["id"] == r["channel_id"]:
            if kind in ("parado", "cancelado"):
                self._mass_end(stopped=True)
                return
            if kind == "erro":
                self._mass_after(self.batch_cur, f"Erro: {text}")
            elif not (complete and r.get("leave")):
                self._mass_after(self.batch_cur, "Não foi até o fim, não saiu")
            # se foi até o fim, _srv_leave já foi chamado e o _left segue a fila
        self._render_srv()

    # ---------- atualização ----------
    UPDATE_EVERY_MS = 2 * 60 * 1000    # com o app aberto, procura a cada 2 minutos (igual nos 3 apps)

    def _update_tick(self):
        if self.update_pending:
            if self._can_restart():
                self._show_updating(self.update_pending)
        else:
            threading.Thread(target=self._check_update, daemon=True).start()
        # na tela da key procura a cada 1 min (a pessoa está parada esperando); com o app aberto, a cada 2 min
        self.after(60 * 1000 if self.screen == "key" else self.UPDATE_EVERY_MS, self._update_tick)

    def _check_update(self):
        try:
            info = install_update()
        except Exception as e:
            if not self._update_warned:      # sem internet: avisa uma vez só
                self._update_warned = True
                self.events.put(("log", {"text": f"Não deu pra procurar atualização ({e}).", "color": FAINT}))
            return
        if info:
            self.events.put(("updated", info))

    def _can_restart(self):
        """Só reabre parado: nunca no meio de uma limpeza nem com o token digitado pela metade."""
        if self._guardando or self.phase != "idle" or self.closer or self.mandador or self.sv["lphase"] == "saindo":
            return False
        if self.screen == "login" and self.lg_token.get().strip():
            return False
        if self.screen == "key" and not self.key_btn.enabled:
            return False                 # no meio de conferir a key
        return True

    def _updated(self, info):
        v = info["versao"]
        news = info.get("novidades") or ""
        self.update_pending = info
        self.write(f"CL atualizado para a versão {v}." + (f" Novidades: {news}" if news else ""), GREEN)
        if self._can_restart():
            self.set_status(f"Atualizando para {v}…", GREEN)
            self._show_updating(info)
        else:
            self.write("O CL reabre na versão nova assim que a limpeza terminar.", MUTED)

    # ---------- tela "Atualizando" (o mesmo cartão nos 3 apps) ----------
    UPDATE_WAIT_MS = 2800     # quanto o cartão fica na tela antes de reabrir (igual nos 3)

    def _icon_small(self):
        if getattr(self, "_icon_s", None) is None:
            f = max(1, round(64 / S(36)))
            self._icon_s = self._icon.subsample(f) if f > 1 else self._icon
        return self._icon_s

    def _card_atualizando(self, parent, v, news):
        """Ícone, "Atualizando o CL", "Indo pra versão N. Ele reabre sozinho em instantes.", novidades e barrinha."""
        card = tk.Frame(parent, bg=INSET, highlightthickness=1, highlightbackground=LINE, padx=S(20), pady=S(18))
        tk.Label(card, image=self._icon_small(), bg=INSET).grid(row=0, column=0, rowspan=4, sticky="n", padx=(0, S(12)))
        tk.Label(card, text="Atualizando o CL", bg=INSET, fg=TEXT, font=F_H2, anchor="w").grid(row=0, column=1, sticky="w")
        tk.Label(card, text=f"Indo pra versão {v}. Ele reabre sozinho em instantes.", bg=INSET, fg=MUTED, font=F_SMALL,
                 anchor="w", justify="left", wraplength=S(280)).grid(row=1, column=1, sticky="w", pady=(S(3), 0))
        if news:
            tk.Label(card, text=news[:180], bg=INSET, fg=FAINT, font=F_SMALL, anchor="w", justify="left",
                     wraplength=S(280)).grid(row=2, column=1, sticky="w", pady=(S(7), 0))
        trilho = tk.Frame(card, bg=LINE, height=S(3), width=S(280))
        trilho.grid(row=3, column=1, sticky="w", pady=(S(12), 0))
        trilho.pack_propagate(False)
        bar = tk.Frame(trilho, bg=ACCENT, height=S(3), width=0)
        bar.place(x=0, y=0, relheight=1, width=0)
        steps = 28

        def grow(step=0):
            if step <= steps and bar.winfo_exists():
                bar.place_configure(width=int(S(280) * step / steps))
                self.after(self.UPDATE_WAIT_MS // steps, grow, step + 1)
        grow()
        return card

    def _show_updating(self, info):
        """Padrão dos 3 apps: com a janela na tela o cartão cobre a janela; minimizado, aparece no canto da tela."""
        if getattr(self, "_upd_cover", None) is not None:
            return
        v = info.get("versao", "")
        news = (info.get("novidades") or "").strip()
        try:
            if self.state() == "iconic":
                top = tk.Toplevel(self)
                top.overrideredirect(True)
                top.attributes("-topmost", True)
                top.configure(bg=LINE)
                card = self._card_atualizando(top, v, news)
                card.pack(padx=1, pady=1)
                top.update_idletasks()
                x = top.winfo_screenwidth() - top.winfo_reqwidth() - S(18)
                y = top.winfo_screenheight() - top.winfo_reqheight() - S(60)
                top.geometry(f"+{x}+{y}")
                self._upd_cover = top
            else:
                cover = tk.Frame(self, bg=BG)
                cover.place(x=0, y=0, relwidth=1, relheight=1)
                cover.lift()
                card = self._card_atualizando(cover, v, news)
                card.place(relx=0.5, rely=0.5, anchor="center")
                self._upd_cover = cover
        except Exception:
            self._upd_cover = None
        self.after(self.UPDATE_WAIT_MS, self._restart)

    def _restart(self):
        cover = getattr(self, "_upd_cover", None)
        if not self._can_restart():
            if cover is not None:
                cover.destroy()
                self._upd_cover = None
            return
        try:
            env = dict(os.environ, CL_ATUALIZADO="1")
            subprocess.Popen([sys.executable], cwd=os.path.dirname(sys.executable), close_fds=True, env=env)
        except OSError as e:
            if cover is not None:
                cover.destroy()
                self._upd_cover = None
            self.write(f"Feche e abra o CL para usar a versão nova ({e}).", YELLOW)
            return
        self._saindo_update = True
        self._on_close()

    # ---------- key (igual ao Mira e ao Otimizador) ----------
    def _do_ativar(self):
        k = self.key_field.get().strip()
        if len(k) < 20:
            self.key_msg.config(text=f"Cole a key inteira ({LIC_EXEMPLO}).", fg=RED)
            self._relayout()
            return
        self.key_btn.set_label("Conferindo…", enabled=False)
        self.key_msg.config(text=" ", fg=MUTED)
        self._relayout()

        def work():
            st, msg = Licenca.ativar(k)
            self.events.put(("ativou", {"st": st, "msg": msg}))
        threading.Thread(target=work, daemon=True).start()

    def _ativou(self, d):
        self.key_btn.set_label("Ativar")
        if d["st"] == Licenca.OK:
            self.key_msg.config(text=" ", fg=MUTED)
            self._lic_liberado()
        else:
            self.key_msg.config(text=d["msg"], fg=RED)
            self._relayout()

    def _lic_liberado(self):
        """Key válida: entra no app (e liga os sinais pro painel de keys, uma vez só)."""
        if self.session:
            self.show("main")
        elif os.path.exists(CONSENT_FILE):
            self._enter()
        else:
            self.show("consent")
        if self._lic_loops:
            return
        self._lic_loops = True
        ev = "vivo" if self._veio_de_update else "abriu"     # voltar de atualização não conta como "abriu"
        threading.Thread(target=lambda: Licenca.ping(ev), daemon=True).start()
        self._lic_ultima = self._lic_relogio = time.time()
        self.after(4000, self._oferecer_atalho)
        self.after(3000, self._lic_checar)                   # confere a key no servidor logo ao abrir
        self.after(60 * 1000, self._lic_tick)
        self.after(2 * 60 * 1000, self._vivo_tick)

    def _vivo_tick(self):
        """"Estou ligado" a cada 2 min: o painel de keys mostra quem está online e soma o tempo de uso."""
        threading.Thread(target=lambda: Licenca.ping("vivo"), daemon=True).start()
        self.after(2 * 60 * 1000, self._vivo_tick)

    def _lic_tick(self):
        """Re-checa a key de hora em hora (e ao acordar o PC, ou se o servidor recusou o "vivo")."""
        agora = time.time()
        acordou = agora - self._lic_relogio > 180
        self._lic_relogio = agora
        if acordou or Licenca.ping_recusado or agora - self._lic_ultima > 3600:
            Licenca.ping_recusado = False
            self._lic_ultima = agora
            self._lic_checar()
        elif not Licenca.carregar_local():
            self._lic_checar()                               # passou do limite offline
        self.after(60 * 1000, self._lic_tick)

    def _lic_checar(self, manual=False):
        def work():
            st, msg = Licenca.revalidar()
            self.events.put(("lic", {"st": st, "msg": msg, "manual": manual}))
        threading.Thread(target=work, daemon=True).start()

    def _lic_resultado(self, d):
        if d.get("manual"):
            self.pf_check.set_label("Checar agora")
            if d["st"] == Licenca.OK:
                self._pf_aviso("Key conferida. Tudo certo.", GREEN)
            elif d["st"] == Licenca.SEM_CONEXAO:
                self._pf_aviso(d["msg"], YELLOW, segundos=0)
        if Licenca.atual is None and self.screen != "key":
            # perdeu a licença: para o que estiver fazendo e pede a key de novo
            log_cl("Licença perdida: " + d["msg"])
            if self.phase in ("apagando", "pausado", "procurando"):
                try:
                    self.stop()
                except Exception:
                    pass
            self.key_msg.config(text=d["msg"], fg=RED)
            ks = Licenca.key_salva()
            if ks:
                self.key_field.set(ks)
            self.show("key")
        elif self.screen == "perfil":
            self._relayout()

    # ---------- aba Perfil (a mesma nos 3 apps) ----------
    DIAS_SEMANA = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")

    def _pf_tick(self):
        if self.screen == "perfil":
            self._relayout()       # contagem ao vivo
        self.after(1000, self._pf_tick)

    def _pf_aviso(self, texto, cor, segundos=4):
        self._pf_msg = (texto, cor)
        self._relayout()
        if segundos:
            marca = self._pf_msg

            def limpar():
                if self._pf_msg is marca:
                    self._pf_msg = None
                    self._relayout()
            self.after(segundos * 1000, limpar)

    def _pf_checar(self):
        self.pf_check.set_label("Conferindo…", enabled=False)
        self._pf_msg = None
        self._lic_checar(manual=True)

    def _pf_copiar(self):
        k = Licenca.key_salva()
        if not k:
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(k)
            self._pf_aviso("Key copiada.", GREEN)
        except tk.TclError:
            self._pf_aviso("Não deu pra copiar agora, tente de novo.", YELLOW)

    def _pf_mostrar(self):
        self._pf_show_key = not self._pf_show_key
        self._relayout()

    @staticmethod
    def _ha(seg):
        return ("agora há pouco" if seg < 60 else f"há {int(seg // 60)} min" if seg < 3600
                else f"há {int(seg // 3600)} h" if seg < 86400 else f"há {int(seg // 86400)} dias")

    def _layout_perfil(self, y, px, cw, ix, iw, P, gap, panels, win):
        sky = self.sky
        sky.delete("pf_dyn")
        tags = ("ui", "g_perf", "pf_dyn")
        d = Licenca.atual or {}
        p = Licenca.perfil_salvo() or {}
        ks = Licenca.key_salva()
        agora = time.time()
        exp = (d.get("exp") if d else None) or p.get("expira") or 0
        vitalicia = exp == 0
        vence = exp / 1000 if exp else None
        ativada = p.get("ativada", 0) / 1000 if p.get("ativada") else None
        dono = str(p.get("dono") or "").strip()
        id_discord = len(dono) >= 15 and dono.isdigit()   # o painel às vezes guarda o ID do Discord
        nome = dono if dono and not id_discord else "Você"
        final = d.get("k") or (ks[-5:] if ks and len(ks) >= 5 else "?????")
        dias = int(p.get("dias") or 0)
        plano = "vitalícia" if vitalicia else f"plano de {dias} dias" if dias > 0 else "com prazo"

        def txt(x, yy, text, fill, font, anchor="nw", width=None):
            kw = {"width": width} if width else {}
            return sky.create_text(x, yy, text=text, fill=fill, font=font, anchor=anchor, tags=tags, **kw)

        def bb(i):
            return sky.bbox(i) or (0, 0, 0, 0)

        def pill(x, cy, text, color, right=False):
            t = txt(0, 0, text, color, F_SMALL_B)
            x1, y1, x2, y2 = bb(t)
            w, h, padx, pady = x2 - x1, y2 - y1, S(9), S(3)
            left = x - w - 2 * padx if right else x
            top = cy - h / 2 - pady
            round_rect(sky, left, top, left + w + 2 * padx, top + h + 2 * pady, (h + 2 * pady) / 2,
                       fill=mix(BG, color, 0.16), outline=mix(BG, color, 0.45), tags=tags)
            sky.coords(t, left + padx, top + pady)
            sky.tag_raise(t)

        # situação da key
        falta = (vence - agora) if vence else None
        if not d:
            st_txt, st_cor = "Sem key", RED
        elif vitalicia:
            st_txt, st_cor = "Ativa", GREEN
        elif falta <= 0:
            st_txt, st_cor = "Vencida", RED
        elif falta < 3 * 86400:
            st_txt, st_cor = "Vence logo", RED
        elif falta < 7 * 86400:
            st_txt, st_cor = "Vence em breve", YELLOW
        else:
            st_txt, st_cor = "Ativa", GREEN
        cor = RED if falta is not None and falta < 3 * 86400 else YELLOW if falta is not None and falta < 7 * 86400 \
            else ACCENT_HOVER

        # ---------- topo: avatar, nome, situação ----------
        top = y
        av = S(52)
        ax, ay = ix, top + P
        sky.create_oval(ax, ay, ax + av, ay + av, fill=ACCENT, outline="", tags=tags)
        txt(ax + av / 2, ay + av / 2, nome[:1].upper(), "#ffffff", (F_TITLE[0], 18), "center")
        nx = ax + av + S(14)
        n = txt(nx, ay + S(3), nome, TEXT, F_H2)
        if lic_hwid() in DONO_HWIDS:
            pill(bb(n)[2] + S(8), (bb(n)[1] + bb(n)[3]) / 2, "Dono", ACCENT_HOVER)
        txt(nx, bb(n)[3] + S(3), f"Key …{final} · {plano}", MUTED, F_SMALL)
        pill(ix + iw, ay + av / 2, st_txt, st_cor, right=True)
        y = ay + av + P
        panels.append((px, top, px + cw, y, S(16)))

        # ---------- tempo de key ----------
        top = y + gap
        yy = bb(txt(ix, top + P, "Tempo de key", TEXT, F_LABEL))[3] + S(10)
        if not d:
            n = txt(ix, yy, "Sem key", RED, F_TITLE)
            aviso, aviso_cor = "Feche e abra o CL de novo pra colar sua key.", RED
        elif vitalicia:
            n = txt(ix, yy, "∞", ACCENT_HOVER, F_TITLE)
            n = txt(bb(n)[2] + S(10), yy, "Vitalícia", TEXT, F_TITLE)
            aviso, aviso_cor = "Sua key não tem prazo. É só usar.", MUTED
        elif falta <= 0:
            n = txt(ix, yy, "Venceu", RED, F_TITLE)
            aviso, aviso_cor = "Fale com o Samufado pra renovar.", RED
        else:
            x = ix
            f = int(falta)
            for num, uni in ((str(f // 86400), "dias"), (f"{f % 86400 // 3600:02d}", "h"),
                             (f"{f % 3600 // 60:02d}", "min"), (f"{f % 60:02d}", "s")):
                n = txt(x, yy, num, cor, F_TITLE)
                u = txt(bb(n)[2] + S(4), bb(n)[3] - S(7), uni, MUTED, F_SMALL, "sw")
                x = bb(u)[2] + S(16)
            aviso = "Tá acabando: fale com o Samufado pra renovar antes de vencer." if falta < 7 * 86400 else ""
            aviso_cor = cor
        yy = bb(n)[3] + S(12)
        if d and not vitalicia and ativada and vence > ativada:
            total = vence - ativada
            resta = min(1.0, max(0.0, (falta or 0) / total))
            hb = S(8)
            round_rect(sky, ix, yy, ix + iw, yy + hb, hb / 2, fill=FIELD, outline="", tags=tags)
            if resta > 0:
                round_rect(sky, ix, yy, ix + max(hb, iw * resta), yy + hb, hb / 2,
                           fill=RED if falta <= 0 else cor, outline="", tags=tags)
            yy += hb + S(8)
        if ativada:
            txt(ix, yy, f"Ativada em {time.strftime('%d/%m/%Y', time.localtime(ativada))}", MUTED, F_SMALL)
        if vence:
            lt = time.localtime(vence)
            vtxt = f"Vence {self.DIAS_SEMANA[lt.tm_wday]}, {time.strftime('%d/%m/%Y às %H:%M', lt)}"
        else:
            vtxt = "Não vence nunca"
        yy = bb(txt(ix + iw, yy, vtxt, MUTED, F_SMALL, "ne"))[3]
        if aviso:
            yy = bb(txt(ix, yy + S(10), aviso, aviso_cor, F_SMALL, width=iw))[3]
        y = yy + P
        panels.append((px, top, px + cw, y, S(16)))

        # ---------- uso ----------
        if p:
            top = y + gap
            sp = S(10)
            tw = (cw - 2 * sp) / 3
            mins = int(p.get("tempoMin") or 0)
            dur = f"{mins // 60} h {mins % 60:02d} min" if mins >= 60 else f"{mins} min"
            criada = p.get("criada") or 0
            tiles = (("Vezes que abriu", f"{int(p.get('aberturas') or 0):,}".replace(",", ".")),
                     ("Tempo com o CL ligado", dur),
                     ("Key criada em", time.strftime("%d/%m/%Y", time.localtime(criada / 1000)) if criada else "—"))
            bot = top
            for i, (lab, val) in enumerate(tiles):
                x1 = px + i * (tw + sp)
                lb = txt(x1 + S(14), top + S(12), lab, MUTED, F_SMALL, width=tw - S(28))
                bot = max(bot, bb(txt(x1 + S(14), bb(lb)[3] + S(4), val, TEXT, F_H2))[3] + S(12))
            for i in range(3):
                x1 = px + i * (tw + sp)
                panels.append((x1, top, x1 + tw, bot, S(14)))
            y = bot

        # ---------- detalhes ----------
        top = y + gap
        yy = bb(txt(ix, top + P, "Detalhes", TEXT, F_LABEL))[3] + S(10)
        vx = ix + S(150)

        def row(lab, val, mono=False):
            nonlocal yy
            l_ = txt(ix, yy, lab, MUTED, F_BODY)
            v_ = txt(vx, yy, val, TEXT, F_MONO if mono else F_BODY, width=iw - S(150))
            yy = max(bb(l_)[3], bb(v_)[3]) + S(7)
            return v_

        mostrar = self._pf_show_key and ks
        v = row("Key", ks if mostrar else f"CL-•••••-•••••-•••••-{final}", mono=True)
        if ks:
            ly = (bb(v)[1] + bb(v)[3]) / 2
            m = CText(sky, "Esconder" if mostrar else "Mostrar", ACCENT_HOVER, F_SMALL_B, "w", tags=tags)
            m.place(bb(v)[2] + S(12), ly)
            self._link(m, self._pf_mostrar)
            c = CText(sky, "Copiar", ACCENT_HOVER, F_SMALL_B, "w", tags=tags)
            c.place(bb(m.id)[2] + S(12), ly)
            self._link(c, self._pf_copiar)
        hw = lic_hwid()
        row("Computador", f"Presa a este PC ({hw[:8]})")
        row("Versão do CL", f"v{APP_VERSION}")
        uc = Licenca.ultima_checagem()
        row("Última checagem", self._ha(agora - uc) if uc else "—")
        ate = d.get("ate") if d else None
        row("Roda sem internet até", time.strftime("%d/%m às %H:%M", time.localtime(ate / 1000)) if ate else "—")
        yy += S(6)
        win(self.w_pf_check, ix - S(4), yy, S(170), S(48))
        yy += S(48)
        if self._pf_msg:
            yy = bb(txt(ix, yy + S(6), self._pf_msg[0], self._pf_msg[1], F_SMALL, width=iw))[3]
        yy = bb(txt(ix, yy + S(12), "O CL confere a key sozinho de hora em hora. Pra renovar, aumentar o plano ou "
                                    "trocar de PC, fale com o Samufado.", MUTED, F_SMALL, width=iw))[3]
        y = yy + P
        panels.append((px, top, px + cw, y, S(16)))

    # ---------- erro e crash (o mesmo cartão nos 3 apps) ----------
    def _erro_tk(self, exc, val, tb):
        self._erro_mostrar(val, "".join(traceback.format_exception(exc, val, tb)))

    def _erro_thread(self, args):
        if args.exc_type is SystemExit:
            return
        tb = "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback))
        self.events.put(("erro", {"exc": args.exc_value, "tb": tb}))

    @staticmethod
    def _texto_ticket(tb):
        return f"**CL v{APP_VERSION}** — erro em {time.strftime('%d/%m/%Y %H:%M')}\n```\n{tb[-1500:]}\n```"

    def _erro_mostrar(self, exc, tb):
        log_cl("Erro não tratado: " + tb.strip())
        try:
            os.makedirs(APP_DIR, exist_ok=True)
            with open(os.path.join(APP_DIR, "ultimo-erro.txt"), "w", encoding="utf-8") as f:
                f.write(self._texto_ticket(tb))
        except OSError:
            pass
        if self._saindo_update or self._erro_cover is not None or time.time() - self._erro_ultimo < 30:
            return
        self._erro_ultimo = time.time()
        try:
            cover = tk.Frame(self, bg=BG)
            cover.place(x=0, y=0, relwidth=1, relheight=1)
            cover.lift()
            card = tk.Frame(cover, bg=INSET, highlightthickness=1, highlightbackground=LINE, padx=S(22), pady=S(20))
            card.place(relx=0.5, rely=0.5, anchor="center")
            topo = tk.Frame(card, bg=INSET)
            topo.pack(anchor="w")
            tk.Label(topo, image=self._icon_small(), bg=INSET).pack(side="left", padx=(0, S(10)))
            tt = tk.Frame(topo, bg=INSET)
            tt.pack(side="left")
            tk.Label(tt, text="O CL deu um erro", bg=INSET, fg=TEXT, font=F_H2, anchor="w").pack(anchor="w")
            tk.Label(tt, text="Já anotei o que aconteceu. Dá pra continuar usando.", bg=INSET, fg=MUTED,
                     font=F_SMALL, anchor="w").pack(anchor="w")
            curto = f"{type(exc).__name__}: {exc}"[:300]
            tk.Label(card, text=curto, bg=FIELD, fg=RED, font=F_MONO, anchor="w", justify="left",
                     wraplength=S(360), padx=S(12), pady=S(10)).pack(fill="x", pady=(S(14), 0))
            tk.Label(card, text="Se continuar acontecendo, clique em Copiar erro e mande pro Samufado no ticket.",
                     bg=INSET, fg=FAINT, font=F_SMALL, anchor="w", justify="left",
                     wraplength=S(360)).pack(anchor="w", pady=(S(10), 0))
            bts = tk.Frame(card, bg=INSET)
            bts.pack(anchor="w", pady=(S(16), 0))

            def fechar():
                cover.destroy()
                self._erro_cover = None

            def copiar():
                try:
                    self.clipboard_clear()
                    self.clipboard_append(self._texto_ticket(tb))
                    b1.config(text="Copiado!")
                except tk.TclError:
                    pass

            def pasta():
                try:
                    os.makedirs(APP_DIR, exist_ok=True)
                    os.startfile(APP_DIR)
                except OSError:
                    pass
            b1 = self._botao_simples(bts, "Copiar erro", copiar, primary=True)
            self._botao_simples(bts, "Abrir pasta", pasta)
            self._botao_simples(bts, "Continuar", fechar)
            self._erro_cover = cover
        except Exception:
            self._erro_cover = None

    # ---------- guardar no PC (igual ao Fake Voice) ----------
    def _oferecer_atalho(self):
        """Uma vez só, e só pelo pacote: guarda o app numa pasta fixa e cria o atalho."""
        marca = os.path.join(APP_DIR, "atalho.txt")
        if not getattr(sys, "_cl_pacote", False) or guardado() or os.path.exists(marca):
            return
        if (self.update_pending or self._erro_cover is not None or self.screen in ("key", "consent")
                or not self._can_restart()):
            self.after(5000, self._oferecer_atalho)
            return
        try:
            os.makedirs(APP_DIR, exist_ok=True)
            with open(marca, "w", encoding="utf-8") as f:
                f.write("perguntei")
        except OSError:
            return
        self._atalho_cartao("Guardar o CL neste PC?",
                            "Ele cria um atalho na Área de Trabalho, e você não precisa mais extrair o zip pra abrir.",
                            (("Criar atalho", self._guardar), ("Agora não", None)))

    def _atalho_cartao(self, titulo, texto, botoes=()):
        """Cartão por cima de tudo, no mesmo visual do cartão de erro. Clicar num botão fecha ele."""
        self._atalho_fechar()
        cover = self._atalho_cover = tk.Frame(self, bg=BG)
        cover.place(x=0, y=0, relwidth=1, relheight=1)
        cover.lift()
        card = tk.Frame(cover, bg=INSET, highlightthickness=1, highlightbackground=LINE, padx=S(22), pady=S(20))
        card.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(card, text=titulo, bg=INSET, fg=TEXT, font=F_H2).pack(anchor="w")
        tk.Label(card, text=texto, bg=INSET, fg=MUTED, font=F_SMALL, justify="left",
                 wraplength=S(360)).pack(anchor="w", pady=(S(4), 0))
        if botoes:
            bts = tk.Frame(card, bg=INSET)
            bts.pack(anchor="w", pady=(S(16), 0))
            for i, (nome, acao) in enumerate(botoes):
                self._botao_simples(bts, nome, lambda a=acao: (self._atalho_fechar(), a and a()), primary=i == 0)

    def _atalho_fechar(self):
        if self._atalho_cover is not None:
            self._atalho_cover.destroy()
            self._atalho_cover = None

    def _guardar(self):
        self._guardando = True          # não se atualiza no meio da cópia
        self._atalho_cartao("Criando o atalho...", "Leva alguns segundos.")

        def fazer():
            try:
                guardar_no_pc()
                self.events.put(("guardado", None))
            except Exception as e:
                log_cl(f"Atalho: {type(e).__name__}: {e}")
                try:
                    os.remove(os.path.join(APP_DIR, "atalho.txt"))      # pergunta de novo na próxima vez
                except OSError:
                    pass
                self.events.put(("guardado", e))
        threading.Thread(target=fazer, daemon=True).start()

    def _guardou(self, erro):
        self._guardando = False
        if erro:
            self._atalho_cartao("Não deu pra criar o atalho", "O CL continua funcionando por esta pasta.", (("Continuar", None),))
        else:
            self._atalho_cartao("Atalho criado", "Da próxima vez, abra o CL pela Área de Trabalho.", (("Continuar", None),))

    def _botao_simples(self, parent, text, cmd, primary=False):
        bg, fg, hov = (TEXT, "#0b0b0d", "#ffffff") if primary else (FIELD, TEXT, LINE)
        b = tk.Label(parent, text=text, bg=bg, fg=fg, font=F_LABEL, padx=S(14), pady=S(8), cursor="hand2")
        b.pack(side="left", padx=(0, S(8)))
        b.bind("<Button-1>", lambda e: cmd())
        b.bind("<Enter>", lambda e: b.config(bg=hov))
        b.bind("<Leave>", lambda e: b.config(bg=bg))
        return b

    def _on_close(self):
        if Licenca.atual is not None and not self._saindo_update:
            t = threading.Thread(target=lambda: Licenca.ping("fechou", timeout=1.5), daemon=True)
            t.start()
            t.join(1.6)
        if self.run and self.run["deleted"]:
            self.run["finished"] = time.time()
            self.run["status"] = "parado"
            self._save_run()
        self.destroy()

    def _poll(self):
        try:
            while True:
                kind, d = self.events.get_nowait()
                if kind == "log":
                    self.write(d["text"], d.get("color", MUTED))
                elif kind == "channel" and self.run:
                    if self.run["name"] == self.run["channel_id"] or not self.chosen:
                        self.run["name"] = d["name"]
                    self.run["kind"] = d["ctype"]
                elif kind == "total":
                    self.total = max(d["total"] or 0, self.total) if d.get("live") else (d["total"] or 0)
                    if d.get("live") and self.phase in ("apagando", "pausado"):
                        self.counter.config(text=f"de {self.total} apagadas")
                elif kind == "preview":
                    self._preview(d)
                    if self.batch is not None and self.phase == "confirmar":
                        self._main_action()      # em massa: já confirmou lá na aba Servidores
                elif kind == "break":
                    self._on_break(d["seconds"])
                elif kind == "scan":
                    self.counter.config(text=f"apagadas, {d['count']} mensagens lidas")
                    self.set_status("Lendo o canal…", YELLOW)
                elif kind == "deleted":
                    n = d["n"]
                    self.del_times = (self.del_times + [time.time()])[-20:]
                    self.set_number(n)
                    if self.total:
                        self.counter.config(text=f"de {self.total} apagadas")
                        self.bar.set(n / self.total)
                    if self.phase == "apagando":
                        self.set_status("Apagando…", ACCENT_HOVER)
                    self.write(f"Apagada: {d['text']}", MUTED)
                    if self.run:
                        if self.run not in self.history["runs"]:
                            self.history["runs"].append(self.run)   # entra no histórico na 1ª apagada
                        self.run["deleted"] = n
                        self.run["messages"].append({"id": d["id"], "sent": snowflake_ms(d["id"]),
                                                     "content": d["content"], "attachments": d["attachments"]})
                        if n == 1 or n % 25 == 0:
                            self._save_run()
                    self._update_eta()
                elif kind == "done":
                    r = d.get("result", "ok")
                    self.finish(d["text"], GREEN if r == "ok" else MUTED, r, d.get("complete", False))
                elif kind == "error":
                    self.finish(d["text"], RED, "erro")
                elif kind == "login_ok":
                    self._login_ok(d)
                elif kind == "login_fail":
                    self._login_fail(d)
                elif kind == "avatar" and self.session:
                    try:
                        self.avatar_img = round_avatar(d["b64"], S(44))
                        self.sky.itemconfig(self.av_img, image=self.avatar_img)
                    except tk.TclError:
                        pass
                elif kind == "pick_data":
                    self._pick_data(d)
                elif kind == "pick_channels":
                    self._pick_channels(d)
                elif kind == "updated":
                    self._updated(d)
                elif kind == "ativou":
                    self._ativou(d)
                elif kind == "lic":
                    self._lic_resultado(d)
                elif kind == "guardado":
                    self._guardou(d)
                elif kind == "erro":
                    self._erro_mostrar(d["exc"], d["tb"])
                elif kind == "close_plan":
                    self._close_plan(d)
                elif kind == "srv_data":
                    self._srv_data(d)
                elif kind == "srv_chans":
                    self._srv_chans(d)
                elif kind == "left":
                    self._left(d)
                elif kind == "closed":
                    self._closed(d)
                elif kind == "close_done":
                    self._close_done(d)
                elif kind == "md_data":
                    self._md_data(d)
                elif kind == "mandou":
                    self._md_mandou(d)
                elif kind == "mandar_fim":
                    self._md_fim(d)
                elif kind == "pick_fail":
                    self._pick_message(f"Não deu pra carregar: {d['text']}")
        except queue.Empty:
            pass
        if self.phase == "apagando" and time.time() - self._last_eta >= 1:
            self._update_eta()
        self.after(100, self._poll)


if __name__ == "__main__":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("samufado.cl")  # lupinha na barra de tarefas
    except Exception:
        pass
    App().mainloop()
