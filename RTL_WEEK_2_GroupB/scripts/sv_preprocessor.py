import re, os

def preprocess_file(filepath, include_dirs, defines=None):
    if defines is None:
        defines = {}
    output_lines = []
    log = []

    with open(filepath, encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()

    for lineno, line in enumerate(lines, 1):
        stripped = line.strip()

        # Capture `define
        m = re.match(r'`define\s+(\w+)(?:\s+(.*))?', stripped)
        if m:
            key, val = m.group(1), (m.group(2) or '').strip()
            defines[key] = val
            log.append(f'L{lineno}: DEFINE `{key} = "{val}"')
            output_lines.append(f'// [PREPROCESSED] `define {key} {val}\n')
            continue

        # Handle `include
        m = re.match(r'`include\s+"([^"]+)"', stripped)
        if m:
            inc_name = m.group(1)
            found = False
            for d in include_dirs:
                inc_path = os.path.join(d, inc_name)
                if os.path.exists(inc_path):
                    output_lines.append(f'// [INCLUDE START: {inc_name}]\n')
                    sub_lines, sub_log = preprocess_file(inc_path, include_dirs, defines)
                    output_lines.extend(sub_lines)
                    output_lines.append(f'// [INCLUDE END: {inc_name}]\n')
                    log.append(f'L{lineno}: INCLUDED "{inc_name}" from {d}')
                    log.extend(sub_log)
                    found = True
                    break
            if not found:
                log.append(f'L{lineno}: MISSING INCLUDE "{inc_name}" — not found in search dirs')
                output_lines.append(f'// [MISSING INCLUDE: {inc_name}]\n')
            continue

        # Skip `ifdef / `ifndef / `endif (mark them but keep)
        if re.match(r'`(ifdef|ifndef|else|elsif|endif)', stripped):
            log.append(f'L{lineno}: CONDITIONAL directive — {stripped}')
            output_lines.append(f'// [CONDITIONAL] {line}')
            continue

        # Expand macros inline
        def expand(m2):
            name = m2.group(1)
            if name in defines:
                log.append(f'L{lineno}: EXPAND `{name} -> "{defines[name]}"')
                return defines[name]
            return m2.group(0)  # leave unexpanded
        line = re.sub(r'`(\w+)', expand, line)
        output_lines.append(line)

    return output_lines, log


def run_preprocessor(top_file, include_dirs, out_sv, out_log):
    lines, log = preprocess_file(top_file, include_dirs)
    os.makedirs(os.path.dirname(out_sv), exist_ok=True)
    with open(out_sv, 'w') as f:
        f.writelines(lines)
    with open(out_log, 'w') as f:
        f.write('# Preprocessing log\n\n')
        for entry in log:
            f.write(f'- {entry}\n')
    print(f'Done. {len(log)} events logged.')


# SPI — top module is SPI_Top.v
run_preprocessor(
    top_file='rtl/spi/SPI/src/SPI.v', 
    include_dirs=['rtl/spi/SPI/src'], 
    out_sv='outputs/spi/spi_preprocessed.sv',
    out_log='outputs/spi/spi_preprocess_log.md'
)

# AHB — top module is AHB_DUT.sv
run_preprocessor(
    top_file='rtl/ahb/AMBA/AHB/AHB_DUT.sv',
    include_dirs=['rtl/ahb/AMBA/AHB'],
    out_sv='outputs/ahb/ahb_preprocessed.sv',
    out_log='outputs/ahb/ahb_preprocess_log.md'
)