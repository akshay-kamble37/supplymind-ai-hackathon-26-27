import type {NextConfig} from 'next';
// Local builds must never silently connect to a deployed business database.
const backend=process.env.SUPPLYMIND_BACKEND_URL ?? (process.env.VERCEL==='1'?'https://supplymind-ai-hackathon-26-27.onrender.com':'http://127.0.0.1:8000');
const url=new URL(backend);
if(url.protocol!=='https:' && !(url.protocol==='http:'&&['localhost','127.0.0.1'].includes(url.hostname)))throw new Error('Backend HTTPS required');
if(url.username||url.password||url.search||url.hash||url.pathname!=='/')throw new Error('Invalid backend origin');
const config:NextConfig={
 poweredByHeader:false,
 async rewrites(){return [{source:'/api/v1/:path*',destination:url.origin+'/api/v1/:path*'}]},
 async headers(){return [{source:'/:path*',headers:[{key:'X-Content-Type-Options',value:'nosniff'},{key:'X-Frame-Options',value:'DENY'},{key:'Referrer-Policy',value:'same-origin'}]}]}
};
export default config;
