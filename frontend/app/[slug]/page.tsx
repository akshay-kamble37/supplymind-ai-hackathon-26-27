import Link from 'next/link';
import {notFound} from 'next/navigation';
const content:Record<string,{title:string;body:string[]}>={
 about:{title:'About SupplyMind AI',body:['SupplyMind AI is a demonstration supply chain control tower combining business records, optimization, simulation and governed execution.','It helps teams investigate shortages, compare recovery options and record authorized internal transactions. It is not a real supplier marketplace.']},
 features:{title:'Features',body:['Manage inventory, warehouses, orders, offers and suppliers.','Compare recovery proposals and isolated simulations, review workflow evidence and approve internal actions.','Role-based permissions and organization-scoped records protect demonstration workspaces.']},
 help:{title:'Help',body:['Create an account and a fictional organization. Load the laptop example from the dashboard.','Use Workflow analysis or Recovery & approvals to create a proposal. A separate authorized staff member must approve it.','Open the workflow history and audit evidence to inspect the result.']},
 faq:{title:'Frequently asked questions',body:['Does this place real orders? No. Only internal demonstration records are created.','Does the system guarantee delivery? No. Estimates depend on the recorded assumptions and constraints.','Do all languages have full translations? No. Locale choices are available and untranslated labels fall back to English.']},
 contact:{title:'Contact and support',body:['For this demonstration, contact your organization administrator or the project team through the event’s established communication channel.','Do not share credentials, private supplier contracts or personal data in the demonstration.']}
};
export function generateStaticParams(){return Object.keys(content).map(slug=>({slug}))}
export default async function PublicPage({params}:{params:Promise<{slug:string}>}){const {slug}=await params;const data=content[slug];if(!data)notFound();return <main className="welcome"><article className="panel"><Link href="/">← SupplyMind AI</Link><h1>{data.title}</h1>{data.body.map(p=><p key={p}>{p}</p>)}<Link href="/">Open workspace</Link></article></main>}
