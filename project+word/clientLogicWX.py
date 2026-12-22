import wx
import ClientComm
import queue

class MyFrame(wx.Frame):
    def __init__(self,com,recv_queue):
        super().__init__(parent=None, title="Hello World")
        self.recv_queue = recv_queue
        self.com = com
        self.mode = "login"
        self.panel = wx.Panel(self)
        my_sizer = wx.BoxSizer(wx.VERTICAL)
        outer_sizer = wx.BoxSizer(wx.VERTICAL)

        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_timer, self.timer)
        self.timer.Start(100)

        self.text_User = wx.TextCtrl(self.panel, size=(220, 32))
        self.text_User.SetHint("Enter username")

        self.text_Pass = wx.TextCtrl(self.panel, size=(220, 32), style=wx.TE_PASSWORD)
        self.text_Pass.SetHint("Enter password")

        my_sizer.Add(self.text_User, 0, wx.ALL | wx.EXPAND, 5)
        my_sizer.Add(self.text_Pass, 0, wx.ALL | wx.EXPAND, 5)

        self.login_btn = wx.Button(self.panel, label="Log in", size=(220, 40))
        self.login_btn.Bind(wx.EVT_BUTTON, self.on_login)
        my_sizer.Add(self.login_btn, 0, wx.ALL | wx.EXPAND, 5)

        self.signUp_btn = wx.Button(self.panel, label="sign up", size=(220, 40))
        self.signUp_btn.Bind(wx.EVT_BUTTON, self.on_signUp)
        my_sizer.Add(self.signUp_btn, 0, wx.ALL | wx.EXPAND, 5)
        self.status_lbl = wx.StaticText(self.panel, label="")
        my_sizer.Add(self.status_lbl, 0, wx.ALL | wx.ALIGN_CENTER_HORIZONTAL, 5)
        outer_sizer.AddStretchSpacer(1)
        outer_sizer.Add(my_sizer, 0, wx.ALIGN_CENTER_HORIZONTAL | wx.ALL, 20)
        outer_sizer.AddStretchSpacer(1)

        self.panel.SetSizer(outer_sizer)
        self.Bind(wx.EVT_SIZE, self.on_resize)
        self.Show()

    def on_resize(self, event):
        w = self.GetSize().width
        pt = 16 if w > 900 else 10
        box = (340, 44) if w > 900 else (220, 32)
        btn = (340, 56) if w > 900 else (220, 40)

        #it does a for each loop for each one of this 4
        for c in (self.text_User, self.text_Pass, self.login_btn, self.signUp_btn):
            f = c.GetFont()
            f.SetPointSize(pt)
            c.SetFont(f)
            c.SetMinSize(btn if c in (self.login_btn, self.signUp_btn) else box)



        self.panel.Layout()
        event.Skip()

    def on_signUp(self, event):
        if self.mode == "login":
            self.mode = "signup"
            self.login_btn.SetLabel("Create account")
            self.signUp_btn.SetLabel("Back")
        else:
            #means rn i am in sign up and someone pressed back button
            self.mode = "login"
            self.login_btn.SetLabel("Log in")
            self.signUp_btn.SetLabel("sign up")
        self.panel.Layout()

    def on_login(self, event):
        user = self.text_User.GetValue()
        passw = self.text_Pass.GetValue()

        if self.mode == "login":
            msg = f"login,{user},{passw}"
            self.com.send_msg(msg)
            self.status_lbl.SetLabel("Logging in...")
        else:
            msg = f"signup,{user},{passw}"
            self.com.send_msg(msg)
            self.status_lbl.SetLabel("Signing up...")

        self.panel.Layout()

    def on_timer(self, event):
        try:
            reply = self.recv_queue.get_nowait()
        except queue.Empty:
            return

        if reply == "GOODlogin":
            self.status_lbl.SetLabel("Login successful!")
            print("login worked!!!")
        elif reply == "BADlogin":
            self.status_lbl.SetLabel("Invalid username or password.")
            print("login failed")
        elif reply == "userExists":
            self.status_lbl.SetLabel("Username already exists.")
            print("username taken")
        elif reply == "GOODsignup":
            self.status_lbl.SetLabel("Account created! You can log in now.")
            print("sign up worked!!!")
            self.mode = "login"
            self.login_btn.SetLabel("Log in")
            self.signUp_btn.SetLabel("sign up")
            self.panel.Layout()

        self.panel.Layout()

if __name__ == "__main__":
    recv_queue = queue.Queue()
    com = ClientComm.ClientComm("127.0.0.1", 7766, recv_queue)
    app = wx.App()
    frame = MyFrame(com,recv_queue)
    app.MainLoop()