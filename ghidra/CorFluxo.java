// Relações entre operações de cor. Somente leitura do projeto de análise.
//@category Studies
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import ghidra.app.decompiler.*;
import java.io.*;
import java.nio.file.*;
import java.util.regex.*;

public class CorFluxo extends GhidraScript {
    public void run() throws Exception {
        Path out = Paths.get(getScriptArgs()[0]);
        String name = currentProgram.getName().replaceAll("[^a-zA-Z0-9._-]", "_");
        Pattern stage = Pattern.compile("(?i).*(chart|shader|tensor|saturation|exposure|contrast|render|pixel|transform|lut|fit).*");
        FunctionIterator functions = currentProgram.getFunctionManager().getFunctions(true);
        DecompInterface dec = new DecompInterface();
        try (BufferedWriter w = Files.newBufferedWriter(out.resolve(name+".fluxo"),StandardOpenOption.CREATE_NEW)) {
            w.write("entry\tfunction\ttarget\tcallee\n");
            if(!dec.openProgram(currentProgram)) throw new IOException("decompiler");
            while (functions.hasNext() && !monitor.isCancelled()) {
                Function fn=functions.next();
                String src=fn.getName();
                if (!stage.matcher(src).matches() || fn.isThunk()) continue;
                w.write(fn.getEntryPoint()+"\t"+src+"\t\t\n");
                for(Function t:fn.getCalledFunctions(monitor)){
                    String label=t.getName();
                    if (stage.matcher(label).matches())
                        w.write(fn.getEntryPoint()+"\t"+src+"\t"+t.getEntryPoint()+"\t"+label+"\n");
                }
                if(getScriptArgs().length==2 && src.equals(getScriptArgs()[1])){
                    DecompileResults res=dec.decompileFunction(fn,30,monitor);
                    if(res.decompileCompleted() && res.getDecompiledFunction()!=null)
                        Files.writeString(out.resolve(name+"-"+fn.getEntryPoint()+".local"),res.getDecompiledFunction().getC(),StandardOpenOption.CREATE_NEW);
                }
            }
        } finally { dec.dispose(); }
        println("COLOR_FLOW "+name);
    }
}
