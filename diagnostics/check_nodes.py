import sys,threading
sys.path.insert(0,'/data/inseego-screen-demo')
import demo
state={'proxies':demo.api('/proxies')['proxies']};lock=threading.Lock()
groups=demo.selector_groups(state)
groups.sort(key=lambda name:name=='GLOBAL')
if not groups: raise SystemExit('No selector groups to check')
group=groups[0];current=state['proxies'][group]['now']
demo.node_action(group,current,False,state,lock)
print('Same-choice selection accepted:',state.get('node_message')=='节点已切换',flush=True)
print('Choice unchanged:',demo.api('/proxies')['proxies'][group]['now']==current,flush=True)
demo.node_action(group,current,True,state,lock)
print('Delay result:',state.get('delays',{}).get(current),flush=True)
print('Delay message:',state.get('node_message'),flush=True)
