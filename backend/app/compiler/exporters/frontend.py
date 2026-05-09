from typing import Dict, List
import hashlib
from ...schemas.ui import UISchema, UIComponent, UIPage
from ...schemas.export import FileNode

class FrontendExporter:
    def export(self, ui_schema: UISchema) -> List[FileNode]:
        files = []
        
        # 1. Generate package.json
        pkg_content = '{"name": "generated-ui", "version": "1.0.0", "dependencies": {"react": "^18.2.0", "react-dom": "^18.2.0"}}'
        files.append(self._create_node("frontend/package.json", pkg_content))
        
        # 2. Generate Components
        for comp in ui_schema.components:
            comp_content = self._generate_component(comp)
            files.append(self._create_node(f"frontend/src/components/{comp.id}.tsx", comp_content))
            
        # 3. Generate Pages
        for page in ui_schema.pages:
            page_content = self._generate_page(page)
            # Route path normalization (e.g. /dashboard -> Dashboard.tsx)
            file_name = page.route.strip('/').replace('-', '_').title()
            if not file_name:
                file_name = "Index"
            files.append(self._create_node(f"frontend/src/pages/{file_name}.tsx", page_content))
            
        return files

    def _create_node(self, path: str, content: str) -> FileNode:
        content_hash = hashlib.sha256(content.encode('utf-8')).hexdigest()
        return FileNode(path=path, content=content, hash=content_hash, generated_by="FrontendExporter")

    def _generate_component(self, comp: UIComponent) -> str:
        lines = [
            "import React from 'react';",
            "",
            f"export default function {comp.id}() {{"
        ]
        
        if comp.type == "Form":
            lines.append("  return (")
            lines.append(f"    <form className='p-4 border rounded'>")
            lines.append(f"      <h2>{comp.id}</h2>")
            for field in comp.fields:
                lines.append(f"      <div className='my-2'>")
                lines.append(f"        <label>{field.label}</label>")
                req = "required" if field.required else ""
                lines.append(f"        <input type='{field.input_type}' name='{field.name}' {req} className='border p-1 w-full'/>")
                lines.append(f"      </div>")
            lines.append("      <button type='submit' className='bg-blue-500 text-white p-2 rounded'>Submit</button>")
            lines.append("    </form>")
            lines.append("  );")
        else:
            lines.append("  return (")
            lines.append(f"    <div className='p-4 border rounded'>")
            lines.append(f"      <h2>{comp.id} ({comp.type})</h2>")
            lines.append("    </div>")
            lines.append("  );")
            
        lines.append("}")
        return "\n".join(lines)

    def _generate_page(self, page: UIPage) -> str:
        lines = [
            "import React from 'react';"
        ]
        for comp_id in page.components:
            lines.append(f"import {comp_id} from '../components/{comp_id}';")
            
        page_name = page.route.strip('/').replace('-', '_').title() or "Index"
        lines.append("")
        lines.append(f"export default function {page_name}Page() {{")
        lines.append("  return (")
        lines.append(f"    <div className='container mx-auto p-4'>")
        lines.append(f"      <h1 className='text-2xl font-bold mb-4'>{page.title}</h1>")
        for comp_id in page.components:
            lines.append(f"      <{comp_id} />")
        lines.append("    </div>")
        lines.append("  );")
        lines.append("}")
        return "\n".join(lines)
