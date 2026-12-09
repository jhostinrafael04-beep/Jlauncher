package com.example.vanilla;

import org.objectweb.asm.ClassReader;
import org.objectweb.asm.ClassVisitor;
import org.objectweb.asm.ClassWriter;
import org.objectweb.asm.MethodVisitor;
import org.objectweb.asm.Opcodes;

import java.lang.instrument.ClassFileTransformer;
import java.lang.instrument.Instrumentation;
import java.security.ProtectionDomain;

public class RadarAgent {
    public static void premain(String agentArgs, Instrumentation inst) {
        MiRadarVanilla.cargarMapeos();
        final String claseObjetivo = MiRadarVanilla.getClaseMinecraftInterna();
        final String metodoTick = MiRadarVanilla.getMetodoTick();

        inst.addTransformer(new ClassFileTransformer() {
            @Override
            public byte[] transform(ClassLoader loader, String className, Class<?> classBeingRedefined,
                                    ProtectionDomain protectionDomain, byte[] classfileBuffer) {
                if (className == null || !className.equals(claseObjetivo)) {
                    return null;
                }
                try {
                    ClassReader cr = new ClassReader(classfileBuffer);
                    ClassWriter cw = new ClassWriter(cr, ClassWriter.COMPUTE_MAXS);
                    ClassVisitor cv = new ClassVisitor(Opcodes.ASM9, cw) {
                        @Override
                        public MethodVisitor visitMethod(int access, String name, String descriptor,
                                                         String signature, String[] exceptions) {
                            MethodVisitor mv = super.visitMethod(access, name, descriptor, signature, exceptions);
                            if (name.equals(metodoTick) && descriptor.equals("()V")) {
                                return new MethodVisitor(Opcodes.ASM9, mv) {
                                    @Override
                                    public void visitCode() {
                                        super.visitCode();
                                        mv.visitVarInsn(Opcodes.ALOAD, 0);
                                        mv.visitMethodInsn(
                                            Opcodes.INVOKESTATIC,
                                            "com/example/vanilla/MiRadarVanilla",
                                            "onTick",
                                            "(Ljava/lang/Object;)V",
                                            false
                                        );
                                    }
                                };
                            }
                            return mv;
                        }
                    };
                    cr.accept(cv, 0);
                    return cw.toByteArray();
                } catch (Throwable t) {
                    return null;
                }
            }
        });
    }
}
