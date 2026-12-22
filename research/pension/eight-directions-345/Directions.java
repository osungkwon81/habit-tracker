import java.util.*;

final class Directions {
    static final int[] WINDOWS = {12,16,20,24,28,32,39,45,52,60,72,90};
    static final int[][] PAIR_SLOTS = {{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}};
    static final int COUNT = WINDOWS.length * 8 * 8 * 8 * 6;
    static final Frame[] frames = new Frame[346];
    static final int[] targets = new int[346];
    static final int[] power = {1,10,100,1000,10000,100000};
    static final long DRAW_SALT = 0x71D862945F3BA12CL;

    // A frame owns only observations preceding its draw. Ages start with the preceding draw at zero.
    static final class Frame {
        final int[][] digits;
        final BitSet previous = new BitSet();
        final Model[][] cache = new Model[12][];
        final int[] front = new int[100];
        final int[] suffixes = new int[100];
        Frame(int[] observations) {
            digits = new int[Math.min(105, observations.length)][6];
            for (int x : observations) previous.set(x);
            for (int age = 0; age < digits.length; age++) {
                int value = observations[observations.length - 1 - age];
                if (age < 52) { front[value / 10000]++; suffixes[value % 100]++; }
                for (int j = 0; j < 6; j++, value /= 10) digits[age][j] = value % 10;
            }
        }
        Model model(int window, int kind, int mode) {
            if (cache[window] == null) cache[window] = new Model[24];
            int key = (kind - 1) * 8 + mode;
            if (cache[window][key] == null) cache[window][key] = build(kind, mode, WINDOWS[window]);
            return cache[window][key];
        }
        Model build(int kind, int mode, int window) {
            Model model = new Model(kind, mode);
            int length = Math.min(window, digits.length);
            if (kind == 1) {
                for (int age = 0; age < length; age++) {
                    int[] row = digits[age];
                    int weight = mode >= 4 && age * 3 < length ? 3 : 1;
                    model.add(0, row[0], weight);
                    for (int j = 1; j < 6; j++) {
                        int key = model.context(j, row[j-1], row[0]);
                        model.add(key, row[j], weight);
                    }
                }
            } else if (kind == 2) {
                int lag = 1 + mode % 4;
                for (int age = 0; age + lag < length; age++) {
                    for (int j = 0; j < 6; j++) {
                        int from = digits[age + lag][j], current = digits[lag - 1][j];
                        if (mode < 4) {
                            if (from == current) model.add(j, digits[age][j], 2);
                        } else {
                            int delta = Math.floorMod(digits[age][j] - from, 10);
                            model.add(j, (current + delta) % 10, from == current ? 3 : 1);
                        }
                    }
                }
            } else {
                int depth = 2 + mode % 4;
                int[] matches = new int[length - depth];
                for (int after = 0; after < matches.length; after++) {
                    int distance = 0;
                    for (int j = 0; j < 6; j++) for (int t = 0; t < depth; t++) {
                        int diff = Math.abs(digits[t][j] - digits[after + 1 + t][j]);
                        int cost = mode < 4 ? (diff == 0 ? 0 : 1) : Math.min(diff, 10 - diff);
                        distance += (j < 2 ? 3 : 1) * (depth - t) * cost;
                    }
                    matches[after] = distance * 128 + after;
                }
                Arrays.sort(matches);
                int nearest = Math.min(matches.length, 2 + length / 8);
                for (int k = 0; k < nearest; k++) {
                    int[] successor = digits[matches[k] % 128];
                    for (int j = 0; j < 6; j++) model.add(j, successor[j], nearest - k);
                }
            }
            model.finish();
            return model;
        }
    }

    static final class Model {
        final int kind, mode;
        final int[] cumulative;
        Model(int kind, int mode) {
            this.kind = kind;
            this.mode = mode;
            cumulative = new int[kind == 1 ? 510 : 60];
            Arrays.fill(cumulative, 1);
        }
        int context(int j, int lower, int end) {
            int digit = switch (mode % 4) {
                case 0 -> lower;
                case 1 -> end;
                case 2 -> (lower + end) % 10;
                default -> (lower - end + 10) % 10;
            };
            return 1 + 10 * (j - 1) + digit;
        }
        void add(int key, int digit, int count) { cumulative[key * 10 + digit] += count; }
        void finish() {
            for (int j = 0; j < cumulative.length; j++)
                if (j % 10 != 0) cumulative[j] += cumulative[j - 1];
        }
        int sample(int j, int lower, int end, int trust, SplittableRandom rng) {
            if (rng.nextInt(100) >= trust) return rng.nextInt(10);
            int index = kind == 1 && j > 0 ? context(j, lower, end) : j;
            int start = index * 10;
            int pick = rng.nextInt(cumulative[start + 9]), digit = 0;
            while (cumulative[start + digit] <= pick) digit++;
            return digit;
        }
    }

    record Spec(int family, int layout, int variant, int window, int mode, int trust, int option, int shape) {
        static Spec of(int family, int layout, int v) {
            return new Spec(family, layout, v, v % 12, v / 12 % 8, 20 + (v / 96 % 8) * 10,
                    v / 768 % 8, v / 6144 % 6);
        }
        int id() { return family * 1000000 + layout * 100000 + variant + 1; }
        static Spec from(int id) { return of(id / 1000000, id / 100000 % 10, id % 100000 - 1); }
    }

    static final class Player {
        final Spec spec;
        final double[] value = new double[4];
        final int[][] rolling;
        final int[][] shadow = new int[4][4];
        final int[] trial = new int[4], best = new int[4];
        int turn, chosen;
        Player(Spec spec) {
            this.spec = spec;
            this.rolling = spec.family == 6 ? new int[WINDOWS[spec.window]][4] : null;
        }
        boolean adaptive() { return spec.family == 4 || spec.family == 6 || spec.family == 8; }
        int[] predict(Frame frame, long seed, boolean pair) {
            var rng = new SplittableRandom(seed ^ DRAW_SALT);
            if (spec.family == 6) {
                chosen = rng.nextInt(4);
                for (int a = 0; a < 4; a++) {
                    if (value[a] > value[chosen]) chosen = a;
                    fill(frame, pool(frame, a), rng.split(), pair, shadow[a], a == 3);
                }
                return shadow[chosen];
            }
            if (spec.family == 4 || spec.family == 8) {
                double sum = 0;
                for (double weight : value) sum += Math.exp(weight);
                double pick = rng.nextDouble() * sum;
                chosen = 0;
                while (chosen < 3 && (pick -= Math.exp(value[chosen])) >= 0) chosen++;
            }
            Model model = switch (spec.family) {
                case 1,2,3 -> frame.model(spec.window, spec.family, spec.mode);
                case 4 -> pool(frame, chosen);
                case 5 -> frame.model(spec.window, 1 + spec.mode % 3, spec.mode);
                case 8 -> frame.model((spec.window + 3 * chosen) % 12, 1, (spec.mode + chosen) % 8);
                default -> null;
            };
            if (spec.family == 5 || spec.family == 8) {
                int bestScore = Integer.MIN_VALUE;
                int count = 4 + 2 * (spec.option % 4);
                for (int j = 0; j < count; j++) {
                    fill(frame, model, rng, pair, trial, false);
                    int score = jointScore(frame, trial);
                    if (score > bestScore) {
                        System.arraycopy(trial, 0, best, 0, 4);
                        bestScore = score;
                    }
                }
            } else fill(frame, model, rng, pair, best, spec.family == 7 || spec.family == 4 && chosen == 3);
            return best;
        }
        Model pool(Frame frame, int a) {
            if (a == 3) return null;
            return frame.model((spec.window + 3 * a) % 12, a + 1, (spec.mode + a) % 8);
        }
        void fill(Frame frame, Model model, SplittableRandom rng, boolean pair, int[] path, boolean direct) {
            int[] positions = PAIR_SLOTS[spec.shape];
            for (int slot = 0; slot < 4; slot++) {
                int forced = pair && slot == positions[1] ? path[positions[0]] % 10 : -1;
                int attempts = 0;
                while (true) {
                    if (++attempts > 4096) throw new IllegalStateException("No complete issue " + spec.id());
                    int n = direct ? directNumber(rng, path, slot, forced) : sampledNumber(model, rng, forced);
                    if (forced < 0 && PensionPool.used(path, slot, n, 10) || PensionPool.used(path, slot, n, 100)) continue;
                    if (slot > 0 && !PensionPool.compatible(n, path[slot - 1])) continue;
                    if (spec.family != 0 && frame.previous.get(n)) continue;
                    path[slot] = n;
                    break;
                }
            }
        }
        int sampledNumber(Model model, SplittableRandom rng, int forced) {
            int n = 0, lower = 0, end = 0;
            for (int j = 0; j < 6; j++) {
                int trust = spec.trust;
                if (spec.family <= 3) {
                    trust = switch (spec.option) {
                        case 1 -> j < 2 ? trust : trust / 2;
                        case 2 -> j == 0 ? trust / 2 : trust;
                        case 3 -> j < 2 ? trust : 0;
                        case 4 -> j == 1 ? 0 : trust;
                        case 5 -> j < 2 ? trust / 3 : trust;
                        case 6 -> j < 3 ? trust : 100 - trust;
                        case 7 -> j == 0 ? 0 : trust;
                        default -> trust;
                    };
                }
                int digit = j == 0 && forced >= 0 ? forced : model.sample(j, lower, end, trust, rng);
                if (j == 0) end = digit;
                lower = digit;
                n += digit * power[j];
            }
            return n;
        }
        int directNumber(SplittableRandom rng, int[] path, int slot, int forced) {
            int n = rng.nextInt(1000000);
            if (spec.family == 7 && slot > 0 && rng.nextInt(100) < spec.trust) {
                int prior = path[slot - 1];
                int step = WINDOWS[spec.window] * (spec.option + 1);
                n = switch (spec.mode) {
                    case 0 -> (prior + 250000 + rng.nextInt(step * 100)) % 1000000;
                    case 1 -> (999999 - prior + rng.nextInt(1 + step)) % 1000000;
                    case 2 -> (slot * 250000 + n % 250000 + step * 100) % 1000000;
                    case 3 -> (n / 100 * 100 + (path[0] + step * slot + rng.nextInt(10)) % 100);
                    case 4 -> (n / 1000 * 1000 + (prior + step + rng.nextInt(100)) % 1000);
                    case 5 -> (prior / 1000 + n / 1000 * 1000 + step * 7) % 1000000;
                    case 6 -> (n % 100000 + ((path[0] / 100000 + slot + step) % 10) * 100000);
                    default -> (n + slot * 235711 + step * 11) % 1000000;
                };
            }
            return forced < 0 ? n : n / 10 * 10 + forced;
        }
        int jointScore(Frame frame, int[] path) {
            int spread = 0, score = 0;
            for (int j = 0; j < 4; j++) {
                int n = path[j];
                for (int k = 0; k < j; k++) {
                    int other = path[k];
                    for (int p = 0; p < 6; p++) if (n / power[p] % 10 != other / power[p] % 10)
                        spread += p == 1 ? 3 : 1;
                    if (PensionPool.SHAPE[n] != PensionPool.SHAPE[other]) spread += spec.shape % 3;
                }
                int sign = spec.option >= 4 ? -1 : 1;
                score += sign * (frame.suffixes[n % 100] * (2 + spec.shape) + frame.front[n / 10000]);
            }
            return spread * (1 + spec.mode % 3) + score;
        }
        int reward(int[] path, int actual) {
            int hits = 0, two = 0, three = 0;
            for (int n : path) {
                if (n % 10 == actual % 10) hits++;
                if (n % 100 == actual % 100) two++;
                if (n % 1000 == actual % 1000) three++;
            }
            if (hits == 0) return -1;
            return 1 + (hits - 1) * (spec.option % 3) + two * (1 + spec.option / 2) + three * 2;
        }
        void update(int[] path, int actual) {
            if (spec.family == 6) {
                int[] history = rolling[turn++ % rolling.length];
                for (int a = 0; a < 4; a++) {
                    int earned = reward(shadow[a], actual);
                    value[a] += earned - history[a];
                    history[a] = earned;
                }
            } else if (spec.family == 4 || spec.family == 8) {
                double decay = 1.0 - 2.0 / (WINDOWS[spec.window] + 1);
                for (int j = 0; j < 4; j++) value[j] *= decay;
                value[chosen] = Math.max(-5, Math.min(5, value[chosen] + (0.08 + 0.045 * spec.mode) * reward(path, actual)));
            }
        }
    }
}
