param([Parameter(Mandatory=$true)] [string]$Source,[Parameter(Mandatory=$true)] [string]$Destination)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies 'System.Drawing.Common','System.Drawing.Primitives','System.Private.Windows.GdiPlus','System.Private.Windows.Core','System.Console' -TypeDefinition @'
using System;
using System.Drawing;
using System.IO;
using System.Text;
public static class RelicRaster {
    const int Width=960, Height=170;
    static readonly double[] dx={0,92,159,233,277,321,365,411,455,499,545,591,646,692,756,813,850,887,924,963,1001,1024};
    static readonly double[] sx={0,195,337,501,596,693,789,887,987,1084,1182,1278,1371,1471,1605,1732,1808,1887,1965,2045,2120,2171};
    static readonly double[] dyOrb={587,595,627,743,768}, syOrb={161,181,270,500,537};
    static readonly double[] dyMana={587,595,641,746,768};
    static readonly double[] dyRail={587,595,668,730,753,768}, syRail={161,181,320,465,518,537};
    static readonly double[] dyMenu={587,595,662,700,739,768}, syMenu={161,181,325,404,489,537};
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
            if(b.Width!=2172||b.Height!=724)throw new ArgumentException("Expected exact 2172 x 724 source art.");
            int clear=0,opaque=0,floor=0;
            using(var w=new BinaryWriter(File.Create(destination))) {
                w.Write(new byte[]{0,0,2,0,0,0,2,0,0,0,0,0,0,0,0,0});
                w.Write((ushort)Width);w.Write((ushort)Height);w.Write((byte)32);w.Write((byte)8);
                for(int row=Height-1;row>=0;row--) for(int col=0;col<Width;col++){
                    double tx=(col+.5)*1024.0/Width,ty=587+(row+.5)*181.0/Height;
                    double x=Map(tx,dx,sx);
                    double orb=1-Smooth((tx-137)/27);
                    double mana=Smooth((tx-682)/22)*(1-Smooth((tx-801)/22));
                    double menu=Smooth((tx-804)/22);
                    double y=Map(ty,dyRail,syRail);
                    y+=(Map(ty,dyOrb,syOrb)-y)*orb;
                    y+=(Map(ty,dyMana,syOrb)-y)*mana;
                    y+=(Map(ty,dyMenu,syMenu)-y)*menu;
                    int ix=(int)x,iy=(int)y;
                    double fx=x-ix,fy=y-iy;
                    Color c=b.GetPixel(ix,iy), d=b.GetPixel(ix+1,iy), e=b.GetPixel(ix,iy+1),f=b.GetPixel(ix+1,iy+1);
                    double q=(1-fx)*(1-fy)*c.A,r=fx*(1-fy)*d.A,s=(1-fx)*fy*e.A,t=fx*fy*f.A;
                    double sum=q+r+s+t;
                    Color outColor=sum<.5?Color.Transparent:Color.FromArgb((int)(sum+.5),
                      (int)((q*c.R+r*d.R+s*e.R+t*f.R)/sum+.5),
                      (int)((q*c.G+r*d.G+s*e.G+t*f.G)/sum+.5),
                      (int)((q*c.B+r*d.B+s*e.B+t*f.B)/sum+.5));
                    // Dark well mat: keeps scenery out of any fractional gap between the
                    // painted rim and the separate live globe. It contains no data or glow.
                    if(outColor.A<80 && (Well(x,y,195,118)||Well(x,y,1605,117)))
                        outColor=Color.FromArgb(255,17,13,16);
                    if(outColor.A<5)clear++;
                    if(outColor.A>=240){opaque++;if(row==Height-1)floor++;}
                    w.Write(outColor.B);w.Write(outColor.G);w.Write(outColor.R);w.Write(outColor.A);
                }
                w.Write(0L);w.Write(Encoding.ASCII.GetBytes("TRUEVISION-XFILE.\0"));
            }
            if(clear<Width*3||opaque<Width*8||floor<Width*.85)throw new InvalidOperationException("Art lacks clear skyline or a floor-tight heel.");
            Console.WriteLine("Registered alpha plate: " + clear + " clear / " + opaque + " opaque, floor " + floor + " / " + Width);
        }
    }
}
'@
[RelicRaster]::Pack((Resolve-Path -LiteralPath $Source).Path,(Join-Path $PWD $Destination))
