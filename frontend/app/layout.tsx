import type {Metadata} from 'next';
import './globals.css';
export const metadata:Metadata={title:'SupplyMind AI | Control Tower',description:'Evidence-based supply chain planning and governed internal execution'};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}
