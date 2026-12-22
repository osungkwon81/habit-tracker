// Inputs used by the original feature classes. No archived winner lists are loaded.
class Fixed {
    static final int[] real=new int[346],six=new int[346];
}
class Three {
    static final int[] digits=new int[346],five=new int[346];
}
class Four {
    static final int[] truth=new int[346],b=new int[346];
}
class Replay {
    final Features standard=new Features();
    final int[] h=new int[346];
    int[] shifted(int p,int r,int z,int amount){throw new UnsupportedOperationException("No window perturbation in this replay");}
}
