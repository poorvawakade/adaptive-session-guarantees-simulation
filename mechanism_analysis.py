"""Instrumented re-run: classifies why Adaptive RYW/MR violations occur.
Run from the project folder: python mechanism_analysis.py
"""
import random, math, sys
sys.path.insert(0,'.')
from statistics import mean, stdev
from simulator import DistributedStorageSimulator

class Inst(DistributedStorageSimulator):
    def __init__(s,*a,**k):
        super().__init__(*a,**k)
        s.last_write_info={}   # (client,key)->(mode, node, version)
        s.cls={'ryw_total':0,'ryw_lastwrite_weak_node_outside_subset':0,'ryw_other':0,
               'mr_total':0,'mr_on_weak_read':0,'mr_on_strong_read':0,'mr_weak_read_R0':0}
    def handle_write(s,client,key,**k):
        node=client.preferred_node
        mode=s._choose_execution_mode(client,key,'write',s.policy)
        r=super().handle_write(client,key,**k)
        s.last_write_info[(client.client_id,key)]=(mode,node,client.last_written_version[key])
        return r
    def handle_read(s,client,key,**k):
        prev_w=client.last_written_version.get(key); prev_r=client.last_read_version.get(key)
        risk=client.risk_score(key,'read')
        r=super().handle_read(client,key,**k)
        value,version,lat,chk,mode=r
        if prev_w is not None and version<prev_w:
            s.cls['ryw_total']+=1
            m,n,v=s.last_write_info[(client.client_id,key)]
            if m=='weak' and n not in s.key_replicas[key]: s.cls['ryw_lastwrite_weak_node_outside_subset']+=1
            else: s.cls['ryw_other']+=1
        if prev_r is not None and version<prev_r:
            s.cls['mr_total']+=1
            if mode=='weak':
                s.cls['mr_on_weak_read']+=1
                if risk==0: s.cls['mr_weak_read_R0']+=1
            else: s.cls['mr_on_strong_read']+=1
        return r

def run(policy,seed,mig=0.1,nodes=4,clients=20,keys=10,rf=2,n=1000,rr=0.8,thr=1):
    random.seed(seed)
    sim=Inst(num_nodes=nodes,num_clients=clients,num_keys=keys,replication_factor=rf,threshold=thr,policy=policy,seed=seed)
    for _ in range(n):
        c=random.choice(sim.clients);k=random.randint(0,keys-1)
        if random.random()<mig: c.migrate(random.randint(0,nodes-1))
        else: c.clear_migration_flag()
        if random.random()<rr: sim.handle_read(c,k)
        else: sim.handle_write(c,k)
    return sim
def agg(**kw):
    t={}
    for i in range(30):
        s=run('adaptive',42+i,**kw)
        for a,b in s.cls.items(): t[a]=t.get(a,0)+b
    return t
print('base T=1',agg())
print('rf=4',agg(rf=4))
print('nodes=8',agg(nodes=8))
print('T=1 mig .3',agg(mig=.3))
