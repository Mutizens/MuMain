param([Parameter(Mandatory=$true)] [string]$Source,[Parameter(Mandatory=$true)] [string]$Destination)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies 'System.Drawing.Common','System.Drawing.Primitives','System.Private.Windows.GdiPlus','System.Private.Windows.Core','System.Console' -TypeDefinition @'
using System;
using System.Drawing;
using System.IO;
using System.Text;
public static class RelicPanel {
    const int Width=210, Height=420;
    static readonly double[] dx={0,10,200,210};
    static readonly double[] sx={43,96,833,886};
    static readonly double[] dy={0,14,39,405,420};
    static readonly double[] sy={16,100,184,1600,1675};
    static double Map(double n,double[] a,double[] b) {
        for(int i=1;i<a.Length;i++) if(n<=a[i]) return b[i-1]+(b[i]-b[i-1])*(n-a[i-1])/(a[i]-a[i-1]);
        return b[b.Length-1];
    }
    static double Smooth(double t) {t=Math.Max(0,Math.Min(1,t));return t*t*(3-2*t);}
    static bool Well(double x,double y,double cx,double rx) {
        double u=(x-cx)/rx,v=(y-384)/122; return u*u+v*v<1.035;
    }
    public static void Pack(string source,string destination) {
        using(var b=new Bitmap(source)) {
            if(b.Width!=930||b.Height!=1691)throw new ArgumentException("Expected 930 x 1691 panel alpha source art.");
            int clear=0,opaque=0,floor=0;
            using(var w=new BinaryWriter(File.Create(destination))) {
                w.Write(new byte[]{0,0,2,0,0,0,2,0,0,0,0,0,0,0,0,0});
                w.Write((ushort)Width);w.Write((ushort)Height);w.Write((byte)32);w.Write((byte)8);
                for(int row=Height-1;row>=0;row--) for(int col=0;col<Width;col++){
                    double x=Map(col+.5,dx,sx);
                    double y=Map(row+.5,dy,sy);
                    int ix=(int)x,iy=(int)y;
                    double fx=x-ix,fy=y-iy;
                    Color c=b.GetPixel(ix,iy), d=b.GetPixel(ix+1,iy), e=b.GetPixel(ix,iy+1),f=b.GetPixel(ix+1,iy+1);
                    double q=(1-fx)*(1-fy)*c.A,r=fx*(1-fy)*d.A,s=(1-fx)*fy*e.A,t=fx*fy*f.A;
                    double sum=q+r+s+t;
                    Color outColor=sum<.5?Color.Transparent:Color.FromArgb((int)(sum+.5),
                      (int)((q*c.R+r*d.R+s*e.R+t*f.R)/sum+.5),
                      (int)((q*c.G+r*d.G+s*e.G+t*f.G)/sum+.5),
                      (int)((q*c.B+r*d.B+s*e.B+t*f.B)/sum+.5));
                    if(outColor.A<5)clear++;
                    if(outColor.A>=240){opaque++;if(row==Height-1)floor++;}
                    w.Write(outColor.B);w.Write(outColor.G);w.Write(outColor.R);w.Write(outColor.A);
                }
                w.Write(0L);w.Write(Encoding.ASCII.GetBytes("TRUEVISION-XFILE.\0"));
            }
            if(clear<Width*3||opaque<Width*8)throw new InvalidOperationException("Art lacks clear corners or visible metal.");
            Console.WriteLine("Registered alpha plate: " + clear + " clear / " + opaque + " opaque, floor " + floor + " / " + Width);
        }
    }
}
'@
[RelicPanel]::Pack((Resolve-Path -LiteralPath $Source).Path,(Join-Path $PWD $Destination))
