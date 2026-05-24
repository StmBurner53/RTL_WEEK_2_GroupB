import os, csv

def normalize_rtl_dir(rtl_dir, protocol_name, output_dir):
    rows = []
    candidate_tops = []

    for fname in sorted(os.listdir(rtl_dir)):
        fpath = os.path.join(rtl_dir, fname)
        if not os.path.isfile(fpath):
            continue

        ext = os.path.splitext(fname)[1].lower()

        # Classify file type
        if ext == '.sv':
            ftype = 'SystemVerilog'
        elif ext == '.v':
            ftype = 'Verilog'
        elif ext in ('.vh', '.svh'):
            ftype = 'header'
        else:
            ftype = 'other'
            rows.append([fname, ftype, 'non-rtl', 'none', fpath])
            continue

        # Read content to determine role
        with open(fpath, encoding='utf-8', errors='ignore') as f:
            content = f.read()

        # Find module names declared in this file
        import re
        module_names = re.findall(r'\bmodule\s+(\w+)', content)
        instance_names = re.findall(r'\b(\w+)\s+\w+\s*\(', content)

        # Guess role
        fname_lower = fname.lower()
        if 'tb' in fname_lower or 'testbench' in fname_lower:
            role = 'testbench'
        elif 'top' in fname_lower or 'dut' in fname_lower or 'rif' in fname_lower:
            role = 'top_module'
            candidate_tops.append(fname)
        elif 'if' in fname_lower or 'interconnect' in fname_lower:
            role = 'interconnect'
        elif 'master' in fname_lower:
            role = 'submodule_master'
        elif 'slave' in fname_lower:
            role = 'submodule_slave'
        elif ext in ('.vh', '.svh'):
            role = 'header_include'
        else:
            role = 'submodule'

        # Dependency: files included by this file
        includes = re.findall(r'`include\s+"([^"]+)"', content)
        dep = '; '.join(includes) if includes else 'none'

        rows.append([fname, ftype, role, dep, fpath])

    # Write CSV
    os.makedirs(output_dir, exist_ok=True)
    out_csv = os.path.join(output_dir, f'{protocol_name}_file_manifest.csv')
    with open(out_csv, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['filename', 'filetype', 'role', 'dependencies', 'full_path'])
        writer.writerows(rows)

    # Write candidate top modules markdown
    out_md = os.path.join(output_dir, f'{protocol_name}_candidate_top_modules.md')
    with open(out_md, 'w') as f:
        f.write(f'# Candidate top modules — {protocol_name.upper()}\n\n')
        for t in candidate_tops:
            f.write(f'- {t}\n')
        if not candidate_tops:
            f.write('- No clear top module found by name — check manually\n')

    print(f'[{protocol_name.upper()}] Done. {len(rows)} files. Manifest: {out_csv}')


# Run for both protocols
normalize_rtl_dir('rtl/spi/SPI',  'spi',  'outputs/spi')
normalize_rtl_dir('rtl/ahb/AMBA/AHB',  'ahb',  'outputs/ahb')