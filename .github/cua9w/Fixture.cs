
using System; using System.IO; using System.Windows.Forms; using System.Drawing;
class F : Form {
  static string LOG = Environment.GetEnvironmentVariable("FIXTURE_LOG");
  static void L(string s){ lock(typeof(F)){ File.AppendAllText(LOG, DateTime.UtcNow.ToString("HH:mm:ss.fff")+" "+s+"\r\n"); } }
  string n;
  F(string name, int x){
    n=name; Text="CUA9 "+name; StartPosition=FormStartPosition.Manual; Location=new Point(x,60); Size=new Size(460,300);
    var b=new Button{Text=name+" Button", Name=name+"Button", AccessibleName=name+" Button", Location=new Point(20,20), Size=new Size(180,40)};
    b.Click+=(s,e)=>L("click "+n+" Button");
    var t=new TextBox{Name=name+"Field", AccessibleName=name+" Field", Text="seed-"+name, Location=new Point(20,80), Size=new Size(380,30)};
    t.TextChanged+=(s,e)=>L("text "+n+" "+t.Text);
    Controls.Add(b); Controls.Add(t);
    if(name=="Alpha"){
      var m=new Button{Text="Open Modal", AccessibleName="Open Modal", Location=new Point(220,20), Size=new Size(180,40)};
      m.Click+=(s,e)=>{ L("click Open Modal"); var d=new Form{Text="CUA9 Modal", Size=new Size(300,180), StartPosition=FormStartPosition.CenterParent};
        var ok=new Button{Text="Modal OK", AccessibleName="Modal OK", Location=new Point(60,40), Size=new Size(150,40)};
        ok.Click+=(s2,e2)=>{ L("click Modal OK"); d.Close(); }; d.Controls.Add(ok); d.Shown+=(s3,e3)=>L("modal shown"); d.ShowDialog(this); L("modal closed"); };
      Controls.Add(m);
    }
    Activated+=(s,e)=>L("activated "+n); Deactivate+=(s,e)=>L("deactivated "+n);
    Shown+=(s,e)=>L("shown "+n+" pid="+System.Diagnostics.Process.GetCurrentProcess().Id+" hwnd="+Handle.ToInt64());
  }
  [STAThread] static void Main(string[] a){ Application.EnableVisualStyles(); Application.Run(new F(a[0], a[0]=="Alpha"?40:560)); }
}
