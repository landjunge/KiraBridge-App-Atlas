import java.io.File;
import org.jaudiotagger.audio.AudioHeader;
import org.jaudiotagger.audio.AudioFileIO;

class WaveInfo {
    public static void main(String[] args) throws Exception {
        File source = new File(args[0]);
        if (args.length != 1 || !source.isFile() || source.length() > 67108864L ||
            !source.getName().endsWith(".wav")) throw new IllegalArgumentException();
        AudioHeader header = AudioFileIO.read(source).getAudioHeader();
        System.out.printf("Rate=%d Channels=%s Bits=%d%n",
            header.getSampleRateAsNumber(), header.getChannels(), header.getBitsPerSample());
    }
}
