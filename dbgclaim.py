import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), "scripts", "ci"))
import check_work_item_claims as c
base=c.resolve("origin/main","base"); head=c.resolve("HEAD","candidate")
bids,_=c.manifest_map_at(base); hids,_=c.manifest_map_at(head)
intr=set(hids)-set(bids); dup={k for k,v in hids.items() if len(v)>1}
fork=c.merge_base(base,head); ia=c.added_index_ids(base,head,fork)
print("introduced", sorted(intr)[:10])
print("dup", sorted(dup)[:10])
print("index_added", sorted(ia)[:15])
