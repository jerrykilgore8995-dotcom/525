import json
from switch_decks import *
from measure import EVID,base
from bench import execute,control,read
import numpy as np
def main():
    rows=[]
    for name in A_DECKS:
        # Left side terminal 1 grounded and 5 measured for actual full ladder.
        # Independent right chain grounded similarly. Neutral wired through p6.
        for i in range(1,12):
            d=EVID/'switches'/f'{name}_{i}'
            deck=base(a_deck(name,i),15,'Itest 0 w dc .0001')
            deck+=f"Xdeck 0 p5 0 0 p11 w {name}_{i}\n"
            execute(d,deck+control("op\nwrdata op.dat v(w)"))
            R=read(d,'op.dat')[0,1]/.0001
            rows.append({"deck":name,"contact":i,"measured_ohm":float(R)})
    for name in B_DECKS:
        for i in list(range(1,6))+list(range(7,12)):
            d=EVID/'switches'/f'{name}_{i}'
            deck=base(b_deck(name,i),15,'Itest 0 w dc .0001')
            deck+=f"Xdeck 0 p5 w {name}_{i}\n"
            execute(d,deck+control("op\nwrdata op.dat v(w)"))
            R=read(d,'op.dat')[0,1]/.0001
            rows.append({"deck":name,"contact":i,"measured_ohm":float(R)})
    for name,bank in LF_BANKS.items():
        for i,(_,cap) in enumerate(bank):
            d=EVID/'switches'/f'{name}_{i}'
            deck=base(lf_bank(name,i),15,'Vin w 0 dc 0 ac 1')+f"Xbank 0 w {name}_{i}\n"
            execute(d,deck+control("ac lin 1 1000 1000\nwrdata ac.dat i(Vin)"))
            a=read(d,'ac.dat')[0];c=abs(a[2])/(2*np.pi*1000)
            assert abs(c/cap-1)<1e-8
            rows.append({"deck":name,"printed_contact_index":i,"measured_F":float(c)})
    for name,lst in A_DECKS.items():
        for i in range(1,12):
            expected=(sum(v for _,v in lst[0][:i-1]) if i<6 else 0 if i==6 else sum(v for _,v in lst[1][:i-7]))
            actual=next(row['measured_ohm'] for row in rows if row['deck']==name and row['contact']==i)
            assert abs(expected-actual)<1e-5
    for name,lst in B_DECKS.items():
        for i in list(range(1,6))+list(range(7,12)):
            expected=sum(v for _,v in lst[:min(i,12-i)-1])
            actual=next(row['measured_ohm'] for row in rows if row['deck']==name and row['contact']==i)
            assert abs(expected-actual)<1e-5
    (EVID/'switch_results.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(f"{len(rows)} physical contact fixtures passed")
if __name__=="__main__":main()
