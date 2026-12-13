// Estudo estático das relações entre carta, análise e operações de cor.
//@category Studies
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import ghidra.program.model.address.Address;
import ghidra.app.decompiler.*;
import java.io.*;
import java.util.*;
import java.nio.file.*;
import java.util.regex.*;

public class CorRefs extends GhidraScript {
    public void run() throws Exception {
        Path out = Paths.get(getScriptArgs()[0]);
        String name = currentProgram.getName().replaceAll("[^a-zA-Z0-9._-]", "_");
        FunctionManager fm = currentProgram.getFunctionManager();
        Pattern markers = Pattern.compile("(?i)model\\.onnx|saturation|exposure|tensor|contrast|white balance|lut3d|shader");
        Map<String,Function> sample = new LinkedHashMap<>();
        try (BufferedWriter w = Files.newBufferedWriter(out.resolve(name+".tsv"),StandardOpenOption.CREATE_NEW)) {
            w.write("marker\tdata\txref\tentry\tfunction\n");
            DataIterator di = currentProgram.getListing().getDefinedData(true);
            while (di.hasNext() && !monitor.isCancelled()) {
                Data data = di.next();
                if (!data.hasStringValue()) continue;
                Matcher match = markers.matcher(String.valueOf(data.getValue()));
                if (!match.find()) continue;
                String tag = match.group();
                for (Reference ref : getReferencesTo(data.getAddress())) {
                    Function fn = fm.getFunctionContaining(ref.getFromAddress());
                    if (fn==null) continue;
                    w.write(tag+"\t"+data.getAddress()+"\t"+ref.getFromAddress()+"\t"+fn.getEntryPoint()+"\t"+fn.getName()+"\n");
                    if (sample.size()<8 && getScriptArgs().length==2 && tag.equalsIgnoreCase(getScriptArgs()[1]))
                        sample.putIfAbsent(tag,fn);
                }
            }
        }
        DecompInterface decomp = new DecompInterface();
        try {
            if(!decomp.openProgram(currentProgram)) throw new IOException("decompiler");
            for (Function fn:new LinkedHashSet<>(sample.values())) {
                DecompileResults res=decomp.decompileFunction(fn,30,monitor);
                if(!res.decompileCompleted() || res.getDecompiledFunction()==null) continue;
                Path dest=out.resolve(name+"-"+fn.getEntryPoint()+".local");
                StringBuilder calls=new StringBuilder();
                for(Function target:fn.getCalledFunctions(monitor)) calls.append(target.getEntryPoint()+" "+target.getName()+"\n");
                Files.writeString(dest,res.getDecompiledFunction().getC()+"\nCALLS\n"+calls,StandardOpenOption.CREATE_NEW);
            }
        } finally { decomp.dispose(); }
        println("COLOR_DONE "+name+" "+fm.getFunctionCount());
    }
}
