# -*- coding: utf-8 -*-
"""
Created on Tue Mar  3 15:33:16 2026

@author: andre
"""

import database
from gui import App

if __name__ == '__main__':
    database.init_db()
    database.init_automation_table()
    app = App()
    app.mainloop()