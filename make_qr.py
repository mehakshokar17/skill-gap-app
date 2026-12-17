"""Make a QR code for your deployed app.  Usage: python make_qr.py https://your-app.streamlit.app"""
import sys

import qrcode

qrcode.make(sys.argv[1], box_size=12, border=2).save("app_qr.png")
print("Saved app_qr.png. Put it on slide 13 (the live demo slide).")
