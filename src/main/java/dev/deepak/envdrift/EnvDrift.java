package dev.deepak.envdrift;

import java.io.IOException;
import java.nio.file.*;
import java.util.*;

/** Compares a .env.example file with one or more real env files and reports drift. */
public class EnvDrift {

    static Map<String, String> load(Path p) throws IOException {
        Map<String, String> m = new TreeMap<>();
        for (String line : Files.readAllLines(p)) {
            line = line.trim();
            if (line.isEmpty() || line.startsWith("#")) continue;
            if (line.startsWith("export ")) line = line.substring(7).trim();
            int eq = line.indexOf('=');
            if (eq <= 0) continue;
            m.put(line.substring(0, eq).trim(), line.substring(eq + 1).trim());
        }
        return m;
    }

    public static void main(String[] args) throws IOException {
        if (args.length < 2) {
            System.err.println("Usage: EnvDrift <.env.example> <.env> [more env files...]");
            System.exit(2);
        }
        Map<String, String> example = load(Paths.get(args[0]));
        boolean drift = false;
        for (int i = 1; i < args.length; i++) {
            Map<String, String> actual = load(Paths.get(args[i]));
            List<String> missing = new ArrayList<>(), unused = new ArrayList<>(), empty = new ArrayList<>();
            for (String k : example.keySet()) {
                if (!actual.containsKey(k)) missing.add(k);
                else if (actual.get(k).isEmpty() && !example.get(k).isEmpty()) empty.add(k);
            }
            for (String k : actual.keySet()) if (!example.containsKey(k)) unused.add(k);
            System.out.println("== " + args[i]);
            print("MISSING (in example, not set)", missing);
            print("EMPTY (example has a value, this is blank)", empty);
            print("UNDOCUMENTED (set, not in example)", unused);
            if (!missing.isEmpty() || !empty.isEmpty()) drift = true;
        }
        System.exit(drift ? 1 : 0);
    }

    static void print(String title, List<String> keys) {
        System.out.println("  " + title + ": " + (keys.isEmpty() ? "none" : ""));
        for (String k : keys) System.out.println("    - " + k);
    }
}
