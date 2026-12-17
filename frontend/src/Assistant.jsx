import {useEffect,useRef,useState} from "react";
import {BookOpen,Send,ArrowUpRight,Mail,Wifi,Folder,Monitor,ShieldCheck} from "lucide-react";
import {Link} from "react-router-dom";
import {send} from "./api";
import {useData,Wait} from "./ui";
import "./assistant.css";

const prompts=[
  [Mail,"Outlook will not open."],
  [Folder,"I cannot access my shared folder."],
  [Wifi,"My Wi-Fi keeps disconnecting."],
  [Monitor,"How can I troubleshoot a slow computer?"],
  [ShieldCheck,"I am unable to connect to the VPN."]
];

function Source({doc}){
  return <details>
    <summary>{doc.id} · {doc.title}</summary>
    <small>{doc.category} · {doc.source}</small>
    <p>{doc.symptoms}</p>
    <ol>{doc.steps.map(step=><li key={step}>{step}</li>)}</ol>
    <p>{doc.escalation}</p>
  </details>;
}

function Answer({reply}){
  return <div className="guidance">
    <small>{reply.retrieval_mode} · {reply.generation_mode}</small>
    <p className="answer-text">{reply.answer}</p>
    <h3>When to escalate</h3>
    <p>{reply.escalation}</p>
    <Link to="/tickets">Open live tickets <ArrowUpRight size={14}/></Link>
    {reply.citations.map(doc=><Source key={doc.id} doc={doc}/>)}
    {reply.related.length>0&&<details><summary>Related articles</summary>
      {reply.related.map(doc=><Source key={doc.id} doc={doc}/>)}</details>}
    <small>{reply.limitations}</small>
  </div>;
}

export default function Assistant(){
  const {data,error}=useData("/assistant/status");
  const [text,setText]=useState("");
  const [history,setHistory]=useState([]);
  const [busy,setBusy]=useState(false);
  const [failure,setFailure]=useState("");
  const log=useRef(null);
  useEffect(()=>{
    if(log.current) log.current.scrollTop=log.current.scrollHeight;
  },[history,busy]);
  async function ask(input){
    const question=input.trim();
    if(!question||busy)return;
    setBusy(true);setFailure("");setText("");
    try{
      const reply=await send("/assistant/chat",{question});
      setHistory(old=>[...old,reply]);
    }catch(e){
      setFailure(e.message);setText(question);
    }finally{setBusy(false)}
  }
  if(!data)return <Wait error={error}/>;
  return <section className="card assistant">
    <div className="row">
      <h2><BookOpen size={20}/> Knowledge assistant</h2>
      <span className="badge">{data.retrieval_mode} · {data.generation_mode}</span>
    </div>
    <div ref={log} className="conversation" aria-live="polite">
      {!history.length&&!busy&&<div className="suggestions">
        <h3>What can we help you fix?</h3>
        <p>Search {data.documents} demonstration articles for troubleshooting steps and escalation guidance.</p>
        {prompts.map(([Icon,q])=><button key={q} onClick={()=>ask(q)}><Icon size={18}/>{q}<ArrowUpRight size={16}/></button>)}
      </div>}
      {history.map((reply,i)=><div key={i}><div className="question">{reply.question}</div><Answer reply={reply}/></div>)}
      {busy&&<p role="status">Searching support articles…</p>}
      {failure&&<p role="alert">{failure}</p>}
    </div>
    <form onSubmit={e=>{e.preventDefault();ask(text)}}>
      <input aria-label="Support question" placeholder="Describe your IT issue…" required maxLength={600} disabled={busy} value={text} onChange={e=>setText(e.target.value)}/>
      <button className="primary" disabled={busy||!text.trim()}><Send size={16}/> Send</button>
    </form>
    <div className="row"><small>Each question is independent. Leave out passwords and private details.</small>
    {history.length>0&&<button className="link" disabled={busy} onClick={()=>setHistory([])}>Clear chat</button>}</div>
  </section>;
}
