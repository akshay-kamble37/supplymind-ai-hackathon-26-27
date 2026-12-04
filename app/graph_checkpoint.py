"""Native LangGraph checkpoints stored as bounded, server-generated JSON.

One saver instance is scoped to a single job. The caller commits its serialized
checkpoint with the job status, trace and retry metadata in one transaction.
No client-supplied checkpoint, pickle or external deserialization is accepted.
"""
import json
from copy import deepcopy
from langgraph.checkpoint.base import BaseCheckpointSaver, CheckpointTuple, WRITES_IDX_MAP

MAX_BYTES=4_000_000

def plain(value):
    return json.loads(json.dumps(value,allow_nan=False))

class JobSaver(BaseCheckpointSaver):
    def __init__(self,thread_id,saved=None):
        super().__init__()
        self.thread_id=thread_id
        self.data=deepcopy(saved) if saved else {"checkpoints":{},"writes":{}}
        if len(json.dumps(self.data))>MAX_BYTES:raise ValueError("Checkpoint exceeds limit")

    def _scope(self,config):
        c=config["configurable"]
        if c["thread_id"]!=self.thread_id or c.get("checkpoint_ns","")!="":
            raise ValueError("Checkpoint scope mismatch")
        return c.get("checkpoint_id")

    def config(self,checkpoint_id=None):
        c={"thread_id":self.thread_id,"checkpoint_ns":""}
        if checkpoint_id:c["checkpoint_id"]=checkpoint_id
        return {"configurable":c}

    def get_tuple(self,config):
        key=self._scope(config)
        records=self.data["checkpoints"]
        if not key:key=max(records,default=None)
        if key not in records:return None
        item=records[key]
        writes=self.data["writes"].get(key,{})
        return CheckpointTuple(self.config(key),deepcopy(item["checkpoint"]),
            deepcopy(item["metadata"]),self.config(item["parent"]) if item["parent"] else None,
            [(v[0],v[1],deepcopy(v[2])) for v in writes.values()])

    def put(self,config,checkpoint,metadata,new_versions):
        parent=self._scope(config)
        key=checkpoint["id"]
        self.data["checkpoints"][key]=plain({"checkpoint":checkpoint,"metadata":metadata,"parent":parent})
        return self.config(key)

    def put_writes(self,config,writes,task_id,task_path=""):
        key=self._scope(config)
        dest=self.data["writes"].setdefault(key,{})
        for index,(channel,value) in enumerate(writes):
            idx=WRITES_IDX_MAP.get(channel,index)
            ident=f"{task_id}:{idx}"
            if idx>=0 and ident in dest:continue
            dest[ident]=plain([task_id,channel,value])

    def list(self,config,*,filter=None,before=None,limit=None):
        key=self._scope(config) if config else None
        cutoff=self._scope(before) if before else None
        emitted=0
        for cid in sorted(self.data["checkpoints"],reverse=True):
            if key and cid!=key:continue
            if cutoff and cid>=cutoff:continue
            if limit is not None and emitted>=limit:return
            item=self.get_tuple(self.config(cid))
            if filter and any(item.metadata.get(k)!=v for k,v in filter.items()):continue
            yield item
            emitted+=1

    def delete_thread(self,thread_id):
        if thread_id!=self.thread_id:raise ValueError("Checkpoint scope mismatch")
        self.data={"checkpoints":{},"writes":{}}

    def export(self):
        encoded=json.dumps(self.data,allow_nan=False,separators=(",",":"))
        if len(encoded.encode("utf-8"))>MAX_BYTES:raise ValueError("Checkpoint exceeds limit")
        return json.loads(encoded)
