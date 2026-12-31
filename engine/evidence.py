"""Strict full-article input validation and safe evidence reporting."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
from .model import TOPICS

def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()

def load_body_map(path):
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data,dict):
        raise ValueError("Expected an object keyed by exact source URL")
    return data

def merge_bodies(days, body_map):
    result=deepcopy(days)
    matching=set()
    for d in result:
        for article in d["articles"]:
            url=article["url"]
            if url not in body_map:
                continue
            entry=body_map[url]
            if not isinstance(entry,dict):
                raise ValueError("Invalid body record for "+url)
            body=entry.get("body")
            if not isinstance(body,str) or not body.strip():
                raise ValueError("Empty article body: "+url)
            if entry.get("published_date")!=article["published_date"] or entry["published_date"]!=d["date"]:
                raise ValueError("Article publication date mismatch: "+url)
            if entry.get("sha256")!=digest(body):
                raise ValueError("Article body hash mismatch: "+url)
            if article.get("body_sha256") and article["body_sha256"]!=entry["sha256"]:
                raise ValueError("Body hash differs from candidate source manifest: "+url)
            if entry.get("title") and entry["title"]!=article["title"]:
                raise ValueError("Article title mismatch: "+url)
            if entry.get("topic") and entry["topic"]!=article.get("topic","other"):
                raise ValueError("Article topic mismatch: "+url)
            article["body"]=body
            matching.add(url)
    unused=set(body_map)-matching
    if unused:
        raise ValueError(f"{len(unused)} body records do not match any exact source URL in the dataset")
    return result

def evidence_report(days):
    rows=[];total=full=0;missing=[]
    for d in days:
        topics={t:{"total":0,"full":0} for t in TOPICS}
        for a in d["articles"]:
            topic=a.get("topic","other")
            if topic not in TOPICS:
                raise ValueError("Unknown topic: "+str(topic))
            topics[topic]["total"]+=1
            if topic!="other":
                total+=1
                if a.get("body") and isinstance(a["body"],str) and a["body"].strip():
                    full+=1;topics[topic]["full"]+=1
                else:
                    missing.append({"news_date":d["date"],"topic":topic,"url":a["url"]})
            elif a.get("body") and isinstance(a["body"],str) and a["body"].strip():
                topics[topic]["full"]+=1
        rows.append({"news_date":d["date"],"topics":topics})
    return {"days":rows,"own_topic_articles":total,"full_bodies":full,
            "summary_only":total-full,"complete":not missing,"missing":missing}

def require_full_evidence(report):
    if report["missing"]:
        items="; ".join(f"{x['news_date']} {x['topic']}: {x['url']}" for x in report["missing"])
        raise ValueError(f"Full article bodies required for all own-topic evidence; {len(report['missing'])} missing. {items}")
    if report["own_topic_articles"]==0:
        raise ValueError("No own-topic articles in dataset")
